from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.auth import (
    authenticate_admin,
    claim_initial_password,
    create_session_token,
    get_auth_state,
    require_admin,
    verify_session_token,
)
from app.bot import router as bot_router
from app.db import init_db
from app.notifications import send_test_admin_notification, set_bot_instance
from app.realtime import realtime_manager
from app.scheduler import eod_reminder_loop
from app.services import (
    BusinessError,
    admin_cancel_transfer,
    admin_confirm_pickup,
    admin_force_return,
    admin_issue_key,
    admin_verify_return,
    create_key,
    create_user,
    delete_key,
    delete_user,
    export_audit_csv,
    get_settings_dict,
    list_admin_notifications,
    list_audit_cycles,
    list_audit_logs,
    list_keys_with_holders,
    list_pending_returns,
    list_pending_transfers,
    list_unverified_returns,
    list_users,
    regenerate_user_bind_code,
    remind_key_holder,
    remind_user_keys,
    resolve_return,
    send_eod_reminders,
    update_key,
    update_settings,
    update_user,
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("roomflow.main")

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

_bot_status: dict[str, Any] = {
    "configured": False,
    "running": False,
    "username": None,
    "error": None,
}


async def _run_bot_polling(token: str) -> None:
    bot = Bot(token=token)
    dp = Dispatcher()
    dp.include_router(bot_router)
    set_bot_instance(bot)
    try:
        me = await bot.get_me()
        await bot.set_my_commands(
            [
                BotCommand(command="menu", description="Открыть живое меню ключей"),
                BotCommand(command="start", description="Перезапустить меню"),
                BotCommand(command="myid", description="Показать Telegram ID и Chat ID"),
            ]
        )
        _bot_status["configured"] = True
        _bot_status["running"] = True
        _bot_status["username"] = me.username
        _bot_status["error"] = None
        logger.info("Aiogram 3 polling started as @%s", me.username)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        _bot_status["running"] = False
        _bot_status["error"] = str(exc)
        logger.error("Telegram bot polling stopped with error: %s", exc)
    finally:
        set_bot_instance(None)
        await bot.session.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    tasks: list[asyncio.Task[Any]] = []

    scheduler_task = asyncio.create_task(eod_reminder_loop(), name="eod_scheduler")
    tasks.append(scheduler_task)

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if bot_token:
        _bot_status["configured"] = True
        bot_task = asyncio.create_task(_run_bot_polling(bot_token), name="aiogram_polling")
        tasks.append(bot_task)
    else:
        _bot_status["configured"] = False
        _bot_status["running"] = False
        _bot_status["username"] = None
        _bot_status["error"] = None
        logger.info("TELEGRAM_BOT_TOKEN not set — FastAPI admin panel running without Telegram polling.")

    try:
        yield
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(title="RoomFlow", lifespan=lifespan)


def _asset_version() -> str:
    mtimes: list[int] = []
    for rel in ("static/app.js", "static/style.css"):
        p = BASE_DIR / rel
        if p.exists():
            try:
                mtimes.append(p.stat().st_mtime_ns)
            except OSError:
                pass
    return str(max(mtimes)) if mtimes else "1"


@app.middleware("http")
async def _no_stale_frontend_cache(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


class AuthPayload(BaseModel):
    password: str


class KeyPayload(BaseModel):
    name: str
    access_level: str = "standard"


class UserCreatePayload(BaseModel):
    full_name: str
    department: str = ""
    telegram_id: int | None = None
    telegram_username: str | None = None
    role: str = "teacher"
    can_access_restricted: bool = False


class UserUpdatePayload(BaseModel):
    full_name: str
    department: str = ""
    telegram_id: int | None = None
    telegram_username: str | None = None
    role: str = "teacher"
    can_access_restricted: bool = False
    is_active: bool = True


class SettingsPayload(BaseModel):
    admin_chat_id: str = ""
    eod_reminder_time: str = "19:00"
    require_return_confirm: bool = True


class IssueKeyPayload(BaseModel):
    user_id: int


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"asset_v": _asset_version()},
    )


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {"ok": True, "bot": _bot_status}


@app.get("/api/auth/status")
async def auth_status() -> dict[str, Any]:
    return await get_auth_state()


@app.post("/api/auth/setup")
async def auth_setup(payload: AuthPayload) -> dict[str, Any]:
    try:
        claimed = await claim_initial_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not claimed:
        raise HTTPException(status_code=409, detail="Пароль администратора уже настроен.")
    token = create_session_token("admin")
    return {"token": token}


@app.post("/api/auth/login")
async def auth_login(payload: AuthPayload) -> dict[str, Any]:
    ok = await authenticate_admin(payload.password)
    if not ok:
        raise HTTPException(status_code=401, detail="Неверный пароль администратора.")
    token = create_session_token("admin")
    return {"token": token}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    token = websocket.query_params.get("token", "").strip()
    if not token or not verify_session_token(token):
        await websocket.close(code=4401)
        return

    await realtime_manager.connect(websocket)
    try:
        await websocket.send_json({"type": "connected", "bot": _bot_status})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        realtime_manager.disconnect(websocket)


@app.get("/api/dashboard")
async def dashboard(_admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    keys = await list_keys_with_holders()
    users = await list_users()
    pending_returns = await list_pending_returns()
    unverified_returns = await list_unverified_returns()
    pending_transfers = await list_pending_transfers()
    audit_logs = await list_audit_logs(limit=120)
    audit_cycles = await list_audit_cycles(limit=150)
    notifications = await list_admin_notifications(limit=30)
    settings = await get_settings_dict()

    return {
        "keys": keys,
        "users": users,
        "pending_returns": pending_returns,
        "unverified_returns": unverified_returns,
        "pending_transfers": pending_transfers,
        "audit_logs": audit_logs,
        "audit_cycles": audit_cycles,
        "notifications": notifications,
        "settings": settings,
        "bot": _bot_status,
        "ws_clients": realtime_manager.count(),
    }


@app.post("/api/keys")
async def api_create_key(payload: KeyPayload, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await create_key(payload.name, payload.access_level)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/keys/{key_id}")
async def api_update_key(
    key_id: int, payload: KeyPayload, _admin: dict[str, Any] = Depends(require_admin)
) -> dict[str, Any]:
    try:
        return await update_key(key_id, payload.name, payload.access_level)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/keys/{key_id}")
async def api_delete_key(key_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, bool]:
    try:
        await delete_key(key_id)
        return {"ok": True}
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/keys/{key_id}/force-return")
async def api_force_return(key_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await admin_force_return(key_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/keys/{key_id}/confirm-pickup")
async def api_confirm_pickup(key_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await admin_confirm_pickup(key_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/keys/{key_id}/issue")
async def api_issue_key(
    key_id: int, payload: IssueKeyPayload, _admin: dict[str, Any] = Depends(require_admin)
) -> dict[str, Any]:
    try:
        return await admin_issue_key(key_id, payload.user_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/keys/{key_id}/remind")
async def api_remind_key(key_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await remind_key_holder(key_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/transfers/{tx_id}/cancel")
async def api_cancel_transfer(tx_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await admin_cancel_transfer(tx_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/returns/{return_id}/confirm")
async def api_confirm_return(return_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await resolve_return(return_id, confirm=True)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/returns/{return_id}/reject")
async def api_reject_return(return_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await resolve_return(return_id, confirm=False)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/returns/{return_id}/verify")
async def api_verify_return(return_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await admin_verify_return(return_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/users")
async def api_create_user(
    payload: UserCreatePayload, _admin: dict[str, Any] = Depends(require_admin)
) -> dict[str, Any]:
    try:
        return await create_user(
            full_name=payload.full_name,
            department=payload.department,
            telegram_id=payload.telegram_id,
            telegram_username=payload.telegram_username,
            role=payload.role,
            can_access_restricted=payload.can_access_restricted,
        )
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/users/{user_id}")
async def api_update_user(
    user_id: int, payload: UserUpdatePayload, _admin: dict[str, Any] = Depends(require_admin)
) -> dict[str, Any]:
    try:
        return await update_user(
            user_id=user_id,
            full_name=payload.full_name,
            department=payload.department,
            telegram_id=payload.telegram_id,
            telegram_username=payload.telegram_username,
            role=payload.role,
            can_access_restricted=payload.can_access_restricted,
            is_active=payload.is_active,
        )
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/users/{user_id}")
async def api_delete_user(user_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await delete_user(user_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/audit")
async def api_audit(
    action: str = Query(default=""),
    search: str = Query(default=""),
    person: str = Query(default=""),
    key: str = Query(default=""),
    period: str = Query(default=""),
    _admin: dict[str, Any] = Depends(require_admin),
) -> list[dict[str, Any]]:
    return await list_audit_logs(
        action=action,
        search=search,
        person=person,
        key_name=key,
        period=period,
        limit=200,
    )


@app.get("/api/audit/cycles")
async def api_audit_cycles(
    search: str = Query(default=""),
    status: str = Query(default=""),
    person: str = Query(default=""),
    key: str = Query(default=""),
    period: str = Query(default=""),
    _admin: dict[str, Any] = Depends(require_admin),
) -> list[dict[str, Any]]:
    return await list_audit_cycles(
        search=search,
        status_filter=status,
        person_filter=person,
        key_filter=key,
        period=period,
        limit=200,
    )


@app.get("/api/audit/csv")
async def api_audit_csv(
    mode: str = Query(default="cycles"),
    search: str = Query(default=""),
    status: str = Query(default=""),
    person: str = Query(default=""),
    key: str = Query(default=""),
    period: str = Query(default=""),
    action: str = Query(default=""),
    _admin: dict[str, Any] = Depends(require_admin),
) -> Response:
    csv_text = await export_audit_csv(
        mode=mode,
        search=search,
        status_filter=status,
        person_filter=person,
        key_filter=key,
        period=period,
        action=action,
    )
    bom = "\ufeff"
    filename = "roomflow_history_cycles.csv" if mode != "events" else "roomflow_audit_events.csv"
    return PlainTextResponse(
        content=bom + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/users/{user_id}/remind")
async def api_remind_user(user_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await remind_user_keys(user_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/users/{user_id}/regenerate-code")
async def api_regenerate_code(user_id: int, _admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    try:
        return await regenerate_user_bind_code(user_id)
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/settings")
async def api_update_settings(
    payload: SettingsPayload, _admin: dict[str, Any] = Depends(require_admin)
) -> dict[str, str]:
    try:
        return await update_settings(
            payload.admin_chat_id,
            payload.eod_reminder_time,
            require_return_confirm=payload.require_return_confirm,
        )
    except BusinessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/reminders/trigger")
async def api_trigger_reminders(_admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    return await send_eod_reminders(manual=True)


@app.post("/api/notifications/test")
async def api_test_admin_notification(_admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    return await send_test_admin_notification()
