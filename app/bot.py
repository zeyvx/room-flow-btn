from __future__ import annotations

import html
import logging
import math
import os
from typing import Any

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from app.db import format_elapsed_short, format_short_time
from app.notifications import set_teacher_keyboard_provider
from app.services import (
    BusinessError,
    bind_user_by_code,
    cancel_transfer,
    get_key_by_id,
    get_settings_dict,
    get_teacher_active_state,
    get_user_bot_ui_state,
    get_user_by_id,
    get_user_by_telegram,
    list_active_colleagues,
    list_keys_with_holders,
    pickup_key,
    request_key_from_holder,
    request_return,
    request_transfer,
    respond_transfer,
    return_place_label,
    set_user_bot_ui_state,
    set_user_menu_msg_id,
)

logger = logging.getLogger("roomflow.bot")

KEYS_PER_PAGE_TAKE = 8
KEYS_PER_PAGE_BROWSE = 6
TEACHERS_PER_PAGE = 6


class MenuCB(CallbackData, prefix="menu"):
    action: str


class KeysPageCB(CallbackData, prefix="kpage"):
    mode: str
    flt: str
    page: int


class KeyActionCB(CallbackData, prefix="kact"):
    key_id: int
    action: str


class TeacherPageCB(CallbackData, prefix="tpage"):
    key_id: int
    page: int


class TransferTargetCB(CallbackData, prefix="txto"):
    key_id: int
    to_user_id: int


class TransferConfirmCB(CallbackData, prefix="txconf"):
    key_id: int
    to_user_id: int


class TransferRespCB(CallbackData, prefix="txresp"):
    tx_id: int
    decision: str


class NoopCB(CallbackData, prefix="noop"):
    tag: str


router = Router(name="roomflow_router")


def _short_name(full_name: str) -> str:
    parts = full_name.split()
    if len(parts) >= 3:
        return f"{parts[0]} {parts[1][0]}.{parts[2][0]}."
    if len(parts) == 2:
        return f"{parts[0]} {parts[1][0]}."
    return full_name


def _kb_markup(rows: list[list[str]]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=label) for label in row] for row in rows if row],
        resize_keyboard=True,
        is_persistent=True,
    )


def _admin_web_panel_text(user: dict[str, Any]) -> str:
    app_url = os.getenv("APP_URL", "").strip()
    url_line = ""
    if app_url and app_url != "MY_APP_URL" and app_url.startswith(("http://", "https://")):
        url_line = f"\n🌐 <b>Веб-панель:</b> {html.escape(app_url)}\n"
    return (
        "🛡 <b>RoomFlow · Аккаунт администратора</b>\n\n"
        f"👤 <b>{html.escape(user['full_name'])}</b>\n"
        "Выдача ключей, подтверждение возвратов, сотрудники и журнал операций "
        "работают в <b>веб-панели администратора RoomFlow</b>.\n"
        f"{url_line}\n"
        "<i>В этот чат приходят уведомления о событиях. Узнать ID чата: </i><code>/myid</code>"
    )


async def _try_delete_message(message: Message) -> None:
    try:
        await message.delete()
    except Exception:
        pass


async def _send_live_menu(
    message: Message,
    user: dict[str, Any],
    text: str,
    markup: ReplyKeyboardMarkup,
    ui_state: dict[str, Any],
    delete_trigger: bool = True,
) -> None:
    await set_user_bot_ui_state(user["id"], ui_state)
    old_msg_id = user.get("last_menu_msg_id")

    # Send new message with ReplyKeyboardMarkup BEFORE deleting old menu
    # so the persistent bottom keyboard never flickers or vanishes.
    sent = await message.answer(text, parse_mode="HTML", reply_markup=markup)

    if old_msg_id and int(old_msg_id) != sent.message_id and message.bot:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=int(old_msg_id))
        except TelegramBadRequest:
            pass

    if delete_trigger:
        await _try_delete_message(message)

    await set_user_menu_msg_id(user["id"], sent.message_id)


async def _build_home_view(
    user: dict[str, Any],
    notice: str | None = None,
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    state = await get_teacher_active_state(user["id"])
    all_keys = await list_keys_with_holders()
    free_count = sum(1 for k in all_keys if k["status"] == "available")

    held_keys = state["held_keys"]
    self_picked_count = state["self_picked_count"]
    incoming = state["incoming_transfers"]
    outgoing_asks = state.get("outgoing_key_requests") or []
    incoming_asks = [k for k in held_keys if k.get("incoming_key_request")]

    lines = [
        f"🔑 <b>Мои ключи</b> · <b>{html.escape(_short_name(user['full_name']))}</b>",
    ]
    if notice:
        lines.extend(["", f"✅ <i>{html.escape(notice)}</i>"])

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if held_keys:
        lines.append("")
        for idx, k in enumerate(held_keys, start=1):
            lock_tag = " (спецключ)" if k.get("access_level") == "restricted" else ""
            since = format_short_time(k["issued_at"])
            elapsed = format_elapsed_short(k["issued_at"])
            elapsed_part = f" · у вас {elapsed}" if elapsed else ""
            prefix = f"{idx}. " if len(held_keys) > 1 else "• "
            lines.append(
                f"{prefix}<b>{html.escape(k['name'])}</b>{lock_tag}\n"
                f"   Взяли в <code>{html.escape(since)}</code>{html.escape(elapsed_part)}"
            )

            if k.get("pending_return"):
                place = k["pending_return"].get("return_place") or "admin"
                place_txt = {
                    "guard": "на вахте / у охраны",
                    "keybox": "в ключнице",
                }.get(place, "у администратора")
                lines.append(f"   ⏳ <i>Ждёт подтверждения возврата ({place_txt})</i>")
            elif k.get("incoming_key_request"):
                ask_name = _short_name(k["incoming_key_request"]["to_name"])
                lines.append(f"   🙋 <b>Просит коллега:</b> {html.escape(ask_name)}")
            elif k.get("outgoing_transfer"):
                to_name = _short_name(k["outgoing_transfer"]["to_name"])
                lines.append(f"   ⏳ <i>Предложен коллеге {html.escape(to_name)} — ждём ответа</i>")

        if len(held_keys) == 1:
            k = held_keys[0]
            if k.get("pending_return"):
                lbl = "⏳ Ожидает возврата"
                rows.append([lbl])
                buttons[lbl] = {"type": "wait_return_info"}
            elif k.get("incoming_key_request"):
                ask = k["incoming_key_request"]
                accept_lbl = f"✅ Передать ({_short_name(ask['to_name'])})"
                decline_lbl = "❌ Не передавать"
                ret_lbl = "↩️ Сдать ключ"
                rows.append([accept_lbl])
                rows.append([decline_lbl, ret_lbl])
                buttons[accept_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "accept"}
                buttons[decline_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "decline"}
                buttons[ret_lbl] = {"type": "return_confirm", "key_id": k["id"]}
            elif k.get("outgoing_transfer"):
                tx = k["outgoing_transfer"]
                cancel_lbl = "❌ Отменить передачу"
                rows.append([cancel_lbl])
                buttons[cancel_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "cancel"}
            else:
                tr_lbl = "🤝 Передать ключ"
                ret_lbl = "↩️ Сдать ключ"
                rows.append([tr_lbl, ret_lbl])
                buttons[tr_lbl] = {"type": "transfer_pick", "key_id": k["id"]}
                buttons[ret_lbl] = {"type": "return_confirm", "key_id": k["id"]}
        else:
            for k in held_keys:
                if k.get("pending_return"):
                    btn_lbl = f"⏳ {k['name']} — возврат"
                elif k.get("incoming_key_request"):
                    ask_short = _short_name(k["incoming_key_request"]["to_name"])
                    btn_lbl = f"🙋 {k['name']} — просит {ask_short}"
                elif k.get("outgoing_transfer"):
                    to_short = _short_name(k["outgoing_transfer"]["to_name"])
                    btn_lbl = f"⏳ {k['name']} — ждёт {to_short}"
                else:
                    btn_lbl = f"🔑 {k['name']} — действия"
                rows.append([btn_lbl])
                buttons[btn_lbl] = {"type": "manage_key", "key_id": k["id"]}
    else:
        lines.extend(
            [
                "",
                "<i>Сейчас у вас нет ключей на руках.</i>",
                "Нажмите кнопку внизу, чтобы взять свободный ключ или посмотреть, у кого ключи.",
            ]
        )

    if outgoing_asks:
        lines.append("")
        lines.append("🙋 <b>Вы попросили ключ:</b>")
        for req in outgoing_asks[:3]:
            lines.append(
                f"• <b>{html.escape(req['key_name'])}</b> — у <b>{html.escape(_short_name(req['from_name']))}</b> (ждём ответа)"
            )
            cancel_req_lbl = f"❌ Отменить запрос «{req['key_name']}»"
            rows.append([cancel_req_lbl])
            buttons[cancel_req_lbl] = {"type": "tx_resp", "tx_id": req["id"], "decision": "cancel"}

    if len(incoming) == 1:
        tx = incoming[0]
        lock_tag = " (спецключ)" if tx.get("key_access_level") == "restricted" else ""
        lines.extend(
            [
                "",
                f"📥 <b>Вам передают ключ:</b>\n"
                f"• <b>{html.escape(tx['key_name'])}</b>{lock_tag} — от <b>{html.escape(_short_name(tx['from_name']))}</b>",
            ]
        )
        acc_lbl = f"✅ Принять «{tx['key_name']}»"
        dec_lbl = f"❌ Отказаться от «{tx['key_name']}»"
        rows.append([acc_lbl])
        rows.append([dec_lbl])
        buttons[acc_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "accept"}
        buttons[dec_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "decline"}
    elif len(incoming) > 1:
        lines.append("")
        lines.append(f"📥 <b>Вам передают ключи ({len(incoming)}):</b>")
        for tx in incoming[:3]:
            lines.append(
                f"• <b>{html.escape(tx['key_name'])}</b> — от {html.escape(_short_name(tx['from_name']))}"
            )
        inc_open_lbl = f"📥 Посмотреть входящие ({len(incoming)})"
        rows.append([inc_open_lbl])
        buttons[inc_open_lbl] = {"type": "incoming"}

    if self_picked_count == 0:
        if free_count > 0:
            take_lbl = f"🗝 Взять свободный ключ ({free_count})"
        else:
            take_lbl = "🗝 Взять ключ (все заняты)"
        rows.append([take_lbl])
        buttons[take_lbl] = {"type": "browse", "mode": "take", "flt": "free", "page": 1}

    total_incoming = len(incoming) + len(incoming_asks)
    where_lbl = "📍 Где ключи"
    inbox_lbl = f"📥 Входящие ({total_incoming})" if total_incoming > 0 else "📥 Входящие"
    refresh_lbl = "🔄 Обновить"

    rows.append([where_lbl, inbox_lbl])
    rows.append([refresh_lbl])
    buttons[where_lbl] = {"type": "browse", "mode": "browse", "flt": "busy", "page": 1}
    buttons[inbox_lbl] = {"type": "incoming"}
    buttons[refresh_lbl] = {"type": "home"}

    ui_state = {"screen": "home", "buttons": buttons}
    return "\n".join(lines), _kb_markup(rows), ui_state


async def _build_key_manage_view(
    user: dict[str, Any],
    key_id: int,
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    state = await get_teacher_active_state(user["id"])
    target_key = next((k for k in state["held_keys"] if k["id"] == key_id), None)
    if not target_key:
        return await _build_home_view(user)

    via_label = "взяли самостоятельно" if target_key.get("acquired_via", "pickup") == "pickup" else "передал коллега"
    since = format_short_time(target_key["issued_at"])
    elapsed = format_elapsed_short(target_key["issued_at"])
    elapsed_part = f" ({elapsed})" if elapsed else ""
    lock_tag = " (спецключ)" if target_key.get("access_level") == "restricted" else ""

    lines = [
        f"🔑 <b>{html.escape(target_key['name'])}</b>{lock_tag}",
        f"🕒 У вас с <code>{html.escape(since)}</code>{elapsed_part}",
        f"ℹ️ Способ получения: {via_label}",
    ]

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if target_key.get("pending_return"):
        place_txt = return_place_label(target_key["pending_return"].get("return_place"))
        lines.append(f"\n⏳ <b>Ожидает проверки администратора</b> ({html.escape(place_txt)})")
    elif target_key.get("incoming_key_request"):
        ask = target_key["incoming_key_request"]
        lines.append(f"\n🙋 <b>Этот ключ просит:</b> {html.escape(ask['to_name'])}")
        acc_lbl = f"✅ Передать ({_short_name(ask['to_name'])})"
        dec_lbl = "❌ Не передавать"
        ret_lbl = "↩️ Сдать ключ"
        rows.append([acc_lbl])
        rows.append([dec_lbl, ret_lbl])
        buttons[acc_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "accept"}
        buttons[dec_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "decline"}
        buttons[ret_lbl] = {"type": "return_confirm", "key_id": key_id}
    elif target_key.get("outgoing_transfer"):
        tx = target_key["outgoing_transfer"]
        lines.append(f"\n⏳ <b>Предложен коллеге:</b> {html.escape(tx['to_name'])} (ждём ответа)")
        cancel_lbl = "❌ Отменить передачу"
        rows.append([cancel_lbl])
        buttons[cancel_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "cancel"}
    else:
        tr_lbl = "🤝 Передать коллеге"
        ret_lbl = "↩️ Сдать ключ"
        rows.append([tr_lbl])
        rows.append([ret_lbl])
        buttons[tr_lbl] = {"type": "transfer_pick", "key_id": key_id}
        buttons[ret_lbl] = {"type": "return_confirm", "key_id": key_id}

    home_lbl = "🏠 В главное меню"
    rows.append([home_lbl])
    buttons[home_lbl] = {"type": "home"}

    ui_state = {"screen": "manage_key", "key_id": key_id, "buttons": buttons}
    return "\n".join(lines), _kb_markup(rows), ui_state


async def _build_keys_browser_view(
    user: dict[str, Any],
    mode: str,
    flt: str,
    page: int,
    self_picked_count: int,
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    raw_keys = await list_keys_with_holders()
    # Hide keys held by the current user so "Где ключи" only shows other teachers' or free keys
    visible_keys = [k for k in raw_keys if k.get("current_holder_id") != user["id"]]
    free_keys = sorted([k for k in visible_keys if k["status"] == "available"], key=lambda k: k["name"])
    busy_keys = sorted([k for k in visible_keys if k["status"] != "available"], key=lambda k: k["name"])

    if flt == "free":
        keys = free_keys
        per_page = KEYS_PER_PAGE_TAKE
    elif flt == "busy":
        keys = busy_keys
        per_page = KEYS_PER_PAGE_BROWSE
    else:
        keys = sorted(visible_keys, key=lambda k: (0 if k["status"] == "available" else 1, k["name"]))
        per_page = KEYS_PER_PAGE_BROWSE

    total_pages = max(1, math.ceil(len(keys) / per_page))
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    chunk = keys[start : start + per_page]

    can_take_own = self_picked_count == 0
    if mode == "take" and can_take_own and flt == "free":
        lines = [
            "🗝 <b>Взять свободный ключ</b>",
            f"Свободно сейчас: <b>{len(free_keys)}</b>  ·  У коллег: <b>{len(busy_keys)}</b>",
        ]
    else:
        lines = [
            "📍 <b>Где ключи сейчас</b>",
            f"У коллег: <b>{len(busy_keys)}</b>  ·  Свободно: <b>{len(free_keys)}</b>",
        ]

    if total_pages > 1:
        lines.append(f"<i>Страница {page} из {total_pages}</i>")

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if not chunk:
        lines.append("")
        if flt == "free":
            lines.append("<i>Сейчас свободных ключей нет — все на руках у коллег.</i>")
            if busy_keys:
                lines.append("Нажмите «📍 Где занятые ключи», чтобы посмотреть, у кого они сейчас.")
        elif flt == "busy":
            lines.append("<i>Сейчас у коллег нет ни одного ключа — все свободны.</i>")
        else:
            lines.append("<i>Других ключей пока нет.</i>")
    else:
        lines.append("")
        for k in chunk:
            if k["status"] == "available":
                restricted_blocked = k["access_level"] == "restricted" and not user.get("can_access_restricted")
                if restricted_blocked:
                    lines.append(f"• <b>{html.escape(k['name'])}</b> — спецключ (выдаёт только администратор)")
                    btn_lbl = f"🔒 {k['name']} — только через админа"
                elif k["access_level"] == "restricted":
                    lines.append(f"• <b>{html.escape(k['name'])}</b> — свободен (спецключ, доступ открыт)")
                    btn_lbl = (
                        f"🔒 Взять: {k['name']}"
                        if mode == "take" and flt == "free"
                        else f"🔒 {k['name']} — свободен"
                    )
                else:
                    lines.append(f"• <b>{html.escape(k['name'])}</b> — свободен (можно взять)")
                    btn_lbl = (
                        f"🗝 Взять: {k['name']}"
                        if mode == "take" and flt == "free"
                        else f"🗝 {k['name']} — свободен"
                    )
            else:
                holder_short = _short_name(k["holder_name"] or "Коллега")
                since = format_short_time(k["issued_at"])
                elapsed = format_elapsed_short(k["issued_at"])
                elapsed_txt = f", {elapsed}" if elapsed else ""
                is_asked = bool(
                    k.get("pending_transfer_id")
                    and k.get("pending_transfer_initiated_by") == "recipient"
                    and k.get("pending_transfer_to_id") == user["id"]
                )
                if is_asked:
                    lines.append(
                        f"• <b>{html.escape(k['name'])}</b> — у <b>{html.escape(holder_short)}</b> (вы уже попросили)"
                    )
                    btn_lbl = f"🙋 {k['name']} — вы попросили"
                elif k["status"] == "pending_return":
                    lines.append(
                        f"• <b>{html.escape(k['name'])}</b> — <b>{html.escape(holder_short)}</b> уже сдаёт ключ"
                    )
                    btn_lbl = f"⏳ {k['name']} — сдаёт {holder_short}"
                else:
                    lines.append(
                        f"• <b>{html.escape(k['name'])}</b> — сейчас у <b>{html.escape(holder_short)}</b> "
                        f"(с <code>{html.escape(since)}</code>{html.escape(elapsed_txt)})"
                    )
                    btn_lbl = f"👤 {k['name']} — у {holder_short}"

            rows.append([btn_lbl])
            buttons[btn_lbl] = {"type": "key_prompt", "key_id": k["id"]}

        lines.append("")
        if mode == "take" and flt == "free":
            lines.append("<i>Нажмите на нужный ключ внизу экрана, чтобы взять его.</i>")
        else:
            lines.append("<i>Нажмите на нужный ключ внизу, чтобы попросить у коллеги или взять свободный.</i>")

    if total_pages > 1:
        nav_row: list[str] = []
        if page > 1:
            prev_lbl = "◀️ Назад"
            nav_row.append(prev_lbl)
            buttons[prev_lbl] = {"type": "browse", "mode": mode, "flt": flt, "page": page - 1}
        if page < total_pages:
            next_lbl = "Дальше ▶️"
            nav_row.append(next_lbl)
            buttons[next_lbl] = {"type": "browse", "mode": mode, "flt": flt, "page": page + 1}
        if nav_row:
            rows.append(nav_row)

    if mode == "take" and flt == "free":
        busy_switch_lbl = f"📍 Где занятые ({len(busy_keys)})"
        home_lbl = "🏠 В главное меню"
        rows.append([busy_switch_lbl, home_lbl])
        buttons[busy_switch_lbl] = {"type": "browse", "mode": "browse", "flt": "busy", "page": 1}
        buttons[home_lbl] = {"type": "home"}
    else:
        busy_flt_lbl = f"{'✓ ' if flt == 'busy' else ''}У коллег ({len(busy_keys)})"
        free_flt_lbl = f"{'✓ ' if flt == 'free' else ''}Свободные ({len(free_keys)})"
        rows.append([busy_flt_lbl, free_flt_lbl])
        buttons[busy_flt_lbl] = {"type": "browse", "mode": "browse", "flt": "busy", "page": 1}
        buttons[free_flt_lbl] = {"type": "browse", "mode": "browse", "flt": "free", "page": 1}

        all_flt_lbl = f"{'✓ ' if flt == 'all' else ''}Все ключи"
        refresh_lbl = "🔄 Обновить"
        home_lbl = "🏠 В главное меню"
        rows.append([all_flt_lbl, refresh_lbl])
        rows.append([home_lbl])
        buttons[all_flt_lbl] = {"type": "browse", "mode": "browse", "flt": "all", "page": 1}
        buttons[refresh_lbl] = {"type": "browse", "mode": mode, "flt": flt, "page": page}
        buttons[home_lbl] = {"type": "home"}

    ui_state = {
        "screen": "browse",
        "mode": mode,
        "flt": flt,
        "page": page,
        "buttons": buttons,
    }
    return "\n".join(lines), _kb_markup(rows), ui_state


async def _build_ask_key_confirm_view(
    key_row: dict[str, Any],
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    holder = key_row.get("holder_name") or "Коллега"
    since = format_short_time(key_row.get("issued_at"))
    elapsed = format_elapsed_short(key_row.get("issued_at"))
    elapsed_part = f" ({elapsed})" if elapsed else ""
    lock_tag = " (спецключ)" if key_row.get("access_level") == "restricted" else ""
    no_tg_warn = (
        "\n⚠️ <i>У этого коллеги ещё не подключён Telegram-бот — попросите его лично.</i>"
        if not key_row.get("holder_telegram_id")
        else ""
    )
    text = (
        f"🔑 <b>{html.escape(key_row['name'])}</b>{lock_tag}\n"
        f"👤 Сейчас у коллеги: <b>{html.escape(holder)}</b>\n"
        f"🕒 Взят в <code>{html.escape(since)}</code>{elapsed_part}\n\n"
        f"<b>Попросить передать этот ключ вам?</b>{no_tg_warn}"
    )

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if key_row.get("holder_telegram_id"):
        ask_lbl = f"🙋 Да, попросить «{key_row['name']}»"
        rows.append([ask_lbl])
        buttons[ask_lbl] = {"type": "ask_send", "key_id": key_row["id"]}

    back_lbl = "◀️ К списку ключей"
    home_lbl = "🏠 В главное меню"
    rows.append([back_lbl, home_lbl])
    buttons[back_lbl] = {"type": "browse", "mode": "browse", "flt": "busy", "page": 1}
    buttons[home_lbl] = {"type": "home"}

    ui_state = {"screen": "ask_confirm", "key_id": key_row["id"], "buttons": buttons}
    return text, _kb_markup(rows), ui_state


async def _build_pickup_confirm_view(
    key_row: dict[str, Any],
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    lock_line = "\n🔒 <i>Это спецключ (у вас есть допуск).</i>" if key_row["access_level"] == "restricted" else ""
    text = (
        f"🗝 <b>Взять ключ «{html.escape(key_row['name'])}»?</b>{lock_line}\n\n"
        "Нажмите кнопку подтверждения внизу, чтобы записать ключ на себя."
    )

    yes_lbl = f"✅ Да, взять «{key_row['name']}»"
    back_lbl = "◀️ К списку ключей"
    home_lbl = "🏠 В главное меню"

    rows = [
        [yes_lbl],
        [back_lbl, home_lbl],
    ]
    buttons = {
        yes_lbl: {"type": "pickup_confirm", "key_id": key_row["id"]},
        back_lbl: {"type": "browse", "mode": "take", "flt": "free", "page": 1},
        home_lbl: {"type": "home"},
    }
    ui_state = {"screen": "pickup_confirm", "key_id": key_row["id"], "buttons": buttons}
    return text, _kb_markup(rows), ui_state


async def _build_return_confirm_view(
    key_row: dict[str, Any],
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    settings = await get_settings_dict()
    require_confirm = settings.get("require_return_confirm", "1") != "0"
    elapsed = format_elapsed_short(key_row.get("issued_at"))
    elapsed_part = f" · у вас {elapsed}" if elapsed else ""
    mode_note = (
        "После нажатия администратор проверит ключ и подтвердит возврат."
        if require_confirm
        else "После нажатия ключ сразу станет свободным."
    )
    text = (
        f"↩️ <b>Сдать ключ «{html.escape(key_row['name'])}»</b>{elapsed_part}\n\n"
        f"Где вы оставили ключ?\n<i>{mode_note}</i>"
    )

    admin_lbl = "👤 Отдал(а) администратору"
    guard_lbl = "🛡 Оставил(а) на вахте / у охраны"
    keybox_lbl = "🗝 Положил(а) в ключницу"
    home_lbl = "🏠 В главное меню"

    rows = [
        [admin_lbl],
        [guard_lbl],
        [keybox_lbl],
        [home_lbl],
    ]
    buttons = {
        admin_lbl: {"type": "do_return", "key_id": key_row["id"], "place": "admin"},
        guard_lbl: {"type": "do_return", "key_id": key_row["id"], "place": "guard"},
        keybox_lbl: {"type": "do_return", "key_id": key_row["id"], "place": "keybox"},
        home_lbl: {"type": "home"},
    }
    ui_state = {"screen": "return_place", "key_id": key_row["id"], "buttons": buttons}
    return text, _kb_markup(rows), ui_state


async def _build_transfer_teachers_view(
    user: dict[str, Any],
    key_id: int,
    page: int,
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    colleagues = await list_active_colleagues(exclude_user_id=user["id"])
    key_row = await get_key_by_id(key_id)
    key_name = key_row["name"] if key_row else ""
    is_restricted = bool(key_row and key_row["access_level"] == "restricted")

    if is_restricted:
        colleagues = [c for c in colleagues if c.get("can_access_restricted")]

    colleagues = sorted(
        colleagues,
        key=lambda c: (
            0 if c.get("telegram_id") is not None else 1,
            int(c.get("held_keys_count") or 0),
            c["full_name"],
        ),
    )

    total_pages = max(1, math.ceil(len(colleagues) / TEACHERS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * TEACHERS_PER_PAGE
    chunk = colleagues[start : start + TEACHERS_PER_PAGE]

    lock_note = " (спецключ)" if is_restricted else ""
    lines = [
        f"🤝 <b>Передать ключ «{html.escape(key_name)}»</b>{lock_note}",
        "Выберите коллегу, которому хотите передать ключ:",
    ]
    if total_pages > 1:
        lines.append(f"<i>Страница {page} из {total_pages}</i>")

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if not chunk:
        lines.append("")
        if is_restricted:
            lines.append("<i>Нет других сотрудников со спецдопуском — этот ключ можно только сдать администратору.</i>")
            ret_lbl = "↩️ Сдать ключ"
            rows.append([ret_lbl])
            buttons[ret_lbl] = {"type": "return_confirm", "key_id": key_id}
        else:
            lines.append("<i>Пока нет доступных преподавателей.</i>")
    else:
        used_labels: set[str] = set()
        for c in chunk:
            cnt = int(c.get("held_keys_count") or 0)
            has_tg = c.get("telegram_id") is not None
            base_name = _short_name(c["full_name"])
            if not has_tg:
                label = f"⚠️ {base_name} (нет в боте)"
            elif cnt > 0:
                label = f"👤 {base_name} (на руках: {cnt})"
            else:
                label = f"👤 {base_name}"
            if label in used_labels:
                label = f"{label} #{c['id']}"
            used_labels.add(label)
            rows.append([label])
            buttons[label] = {"type": "transfer_target", "key_id": key_id, "to_user_id": c["id"]}

    if total_pages > 1:
        nav_row: list[str] = []
        if page > 1:
            prev_lbl = "◀️ Назад"
            nav_row.append(prev_lbl)
            buttons[prev_lbl] = {"type": "transfer_page", "key_id": key_id, "page": page - 1}
        if page < total_pages:
            next_lbl = "Дальше ▶️"
            nav_row.append(next_lbl)
            buttons[next_lbl] = {"type": "transfer_page", "key_id": key_id, "page": page + 1}
        if nav_row:
            rows.append(nav_row)

    home_lbl = "🏠 В главное меню"
    rows.append([home_lbl])
    buttons[home_lbl] = {"type": "home"}

    ui_state = {
        "screen": "transfer_pick",
        "key_id": key_id,
        "page": page,
        "buttons": buttons,
    }
    return "\n".join(lines), _kb_markup(rows), ui_state


async def _build_transfer_confirm_view(
    key_row: dict[str, Any],
    to_user: dict[str, Any],
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    tg_warn = (
        "\n⚠️ <i>У этого коллеги ещё не подключён Telegram-бот — передача возможна после подключения бота.</i>"
        if not to_user.get("telegram_id")
        else ""
    )
    text = (
        f"🤝 <b>Передать ключ «{html.escape(key_row['name'])}»?</b>\n"
        f"Получатель: <b>{html.escape(to_user['full_name'])}</b>{tg_warn}"
    )

    send_lbl = f"✅ Да, передать коллеге {_short_name(to_user['full_name'])}"
    other_lbl = "◀️ Выбрать другого"
    home_lbl = "🏠 В главное меню"

    rows = [
        [send_lbl],
        [other_lbl, home_lbl],
    ]
    buttons = {
        send_lbl: {"type": "transfer_send", "key_id": key_row["id"], "to_user_id": to_user["id"]},
        other_lbl: {"type": "transfer_pick", "key_id": key_row["id"]},
        home_lbl: {"type": "home"},
    }
    ui_state = {"screen": "transfer_confirm", "buttons": buttons}
    return text, _kb_markup(rows), ui_state


async def _build_incoming_transfers_view(
    user: dict[str, Any],
) -> tuple[str, ReplyKeyboardMarkup, dict[str, Any]]:
    state = await get_teacher_active_state(user["id"])
    incoming = state["incoming_transfers"]
    held_asks = [k for k in state["held_keys"] if k.get("incoming_key_request")]

    rows: list[list[str]] = []
    buttons: dict[str, dict[str, Any]] = {}

    if not incoming and not held_asks:
        text = "📥 <b>Входящие запросы</b>\n\n<i>Сейчас новых передач или просьб от коллег нет.</i>"
    else:
        lines = ["📥 <b>Входящие запросы</b>"]
        if incoming:
            lines.append("")
            lines.append("<b>Вам передают ключ:</b>")
            for idx, tx in enumerate(incoming, start=1):
                lock_tag = " (спецключ)" if tx.get("key_access_level") == "restricted" else ""
                elapsed = format_elapsed_short(tx["created_at"])
                time_note = elapsed or format_short_time(tx["created_at"])
                from_short = _short_name(tx["from_name"])
                lines.append(
                    f"{idx}. <b>{html.escape(tx['key_name'])}</b>{lock_tag} — от <b>{html.escape(from_short)}</b> ({time_note})"
                )
                acc_lbl = f"✅ Принять «{tx['key_name']}» от {from_short}"
                dec_lbl = f"❌ Отказаться от «{tx['key_name']}»"
                rows.append([acc_lbl])
                rows.append([dec_lbl])
                buttons[acc_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "accept"}
                buttons[dec_lbl] = {"type": "tx_resp", "tx_id": tx["id"], "decision": "decline"}

        if held_asks:
            lines.append("")
            lines.append("<b>Коллеги просят ваш ключ:</b>")
            for idx, k in enumerate(held_asks, start=1):
                ask = k["incoming_key_request"]
                to_short = _short_name(ask["to_name"])
                lines.append(
                    f"{idx}. <b>{html.escape(k['name'])}</b> — просит <b>{html.escape(to_short)}</b>"
                )
                give_lbl = f"✅ Передать «{k['name']}» → {to_short}"
                keep_lbl = f"❌ Оставить «{k['name']}» у себя"
                rows.append([give_lbl])
                rows.append([keep_lbl])
                buttons[give_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "accept"}
                buttons[keep_lbl] = {"type": "tx_resp", "tx_id": ask["id"], "decision": "decline"}

        text = "\n".join(lines)

    refresh_lbl = "🔄 Обновить"
    home_lbl = "🏠 В главное меню"
    rows.append([refresh_lbl, home_lbl])
    buttons[refresh_lbl] = {"type": "incoming"}
    buttons[home_lbl] = {"type": "home"}

    ui_state = {"screen": "incoming", "buttons": buttons}
    return text, _kb_markup(rows), ui_state


async def _provide_teacher_home_kb(tg_id: int) -> ReplyKeyboardMarkup | None:
    user = await get_user_by_telegram(tg_id, None)
    if not user or not user["is_active"] or user["role"] != "teacher":
        return None
    _, markup, ui_state = await _build_home_view(user)
    await set_user_bot_ui_state(user["id"], ui_state)
    return markup


set_teacher_keyboard_provider(_provide_teacher_home_kb)


async def _resolve_user_or_deny(tg_user_id: int, username: str | None) -> dict[str, Any] | None:
    user = await get_user_by_telegram(tg_user_id, username)
    if user and user["is_active"]:
        return user
    return None


async def _dispatch_teacher_action(
    message: Message,
    user: dict[str, Any],
    act: dict[str, Any],
    delete_trigger: bool = True,
) -> None:
    atype = act.get("type")

    if atype == "home":
        text, markup, ui_state = await _build_home_view(user)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "incoming":
        text, markup, ui_state = await _build_incoming_transfers_view(user)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "wait_return_info":
        text, markup, ui_state = await _build_home_view(
            user,
            notice="Передайте ключ администратору или на вахту — заявка ждёт подтверждения.",
        )
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "browse":
        state = await get_teacher_active_state(user["id"])
        self_picked_count = state["self_picked_count"]
        mode = str(act.get("mode") or "browse")
        flt = str(act.get("flt") or ("free" if mode == "take" else "busy"))
        page = int(act.get("page") or 1)
        if mode == "take" and self_picked_count >= 1:
            self_key = state["self_picked_key"]
            key_name = self_key["name"] if self_key else ""
            text, markup, ui_state = await _build_home_view(
                user,
                notice=f"У вас уже есть «{key_name}». Сначала сдайте его или попросите нужный ключ у коллеги в «Где ключи».",
            )
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        text, markup, ui_state = await _build_keys_browser_view(
            user=user,
            mode=mode,
            flt=flt,
            page=page,
            self_picked_count=self_picked_count,
        )
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "manage_key":
        text, markup, ui_state = await _build_key_manage_view(user, int(act["key_id"]))
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "key_prompt":
        key_id = int(act["key_id"])
        key_row = await get_key_by_id(key_id)
        if not key_row:
            text, markup, ui_state = await _build_home_view(user, notice="Ключ не найден.")
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        if key_row["status"] != "available":
            if key_row["current_holder_id"] == user["id"]:
                text, markup, ui_state = await _build_home_view(user, notice="Этот ключ уже у вас.")
                await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
                return
            holder = key_row["holder_name"] or "другой преподаватель"
            if key_row["status"] == "pending_return":
                text, markup, ui_state = await _build_home_view(
                    user,
                    notice=f"Ключ «{key_row['name']}» коллега {holder} уже сдаёт администратору.",
                )
                await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
                return
            if key_row["access_level"] == "restricted" and not user["can_access_restricted"]:
                text, markup, ui_state = await _build_home_view(
                    user,
                    notice=f"«{key_row['name']}» — спецключ. У вас нет допуска — обратитесь к администратору.",
                )
                await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
                return
            text, markup, ui_state = await _build_ask_key_confirm_view(key_row)
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return

        state = await get_teacher_active_state(user["id"])
        if state["self_picked_count"] >= 1:
            self_key = state["self_picked_key"]
            text, markup, ui_state = await _build_home_view(
                user,
                notice=f"«{key_row['name']}» свободен, но у вас уже есть «{self_key['name']}». Сначала сдайте его.",
            )
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        if key_row["access_level"] == "restricted" and not user["can_access_restricted"]:
            text, markup, ui_state = await _build_home_view(
                user,
                notice=f"«{key_row['name']}» — спецключ. Попросите администратора выдать его.",
            )
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        text, markup, ui_state = await _build_pickup_confirm_view(key_row)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "pickup_confirm":
        try:
            res = await pickup_key(user["id"], int(act["key_id"]))
            notice = f"Ключ «{res['key_name']}» теперь записан на вас."
        except BusinessError as exc:
            notice = str(exc)
        text, markup, ui_state = await _build_home_view(user, notice=notice)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "ask_send":
        try:
            res = await request_key_from_holder(user["id"], int(act["key_id"]))
            notice = f"Попросили «{res['key_name']}» у {_short_name(res['holder_name'])}."
        except BusinessError as exc:
            notice = str(exc)
        text, markup, ui_state = await _build_home_view(user, notice=notice)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "return_confirm":
        key_row = await get_key_by_id(int(act["key_id"]))
        if not key_row or key_row["current_holder_id"] != user["id"]:
            text, markup, ui_state = await _build_home_view(user, notice="Этот ключ не закреплён за вами.")
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        text, markup, ui_state = await _build_return_confirm_view(key_row)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "do_return":
        try:
            res = await request_return(user["id"], int(act["key_id"]), return_place=str(act.get("place") or "admin"))
            if res.get("instant"):
                notice = f"Сдан ключ «{res['key_name']}» ({res['return_place_label']})."
            else:
                notice = f"Заявка на возврат «{res['key_name']}» отправлена."
        except BusinessError as exc:
            notice = str(exc)
        text, markup, ui_state = await _build_home_view(user, notice=notice)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype in ("transfer_pick", "transfer_page"):
        key_id = int(act["key_id"])
        page = int(act.get("page") or 1)
        text, markup, ui_state = await _build_transfer_teachers_view(user, key_id, page=page)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "transfer_target":
        key_row = await get_key_by_id(int(act["key_id"]))
        to_user = await get_user_by_id(int(act["to_user_id"]))
        if not key_row or key_row["current_holder_id"] != user["id"]:
            text, markup, ui_state = await _build_home_view(user, notice="Этот ключ больше не закреплён за вами.")
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        if not to_user or not to_user["is_active"] or to_user["role"] != "teacher":
            text, markup, ui_state = await _build_home_view(user, notice="Выбранный преподаватель недоступен.")
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        if key_row["access_level"] == "restricted" and not to_user["can_access_restricted"]:
            text, markup, ui_state = await _build_home_view(
                user,
                notice=f"У коллеги {to_user['full_name']} нет допуска к спецключу «{key_row['name']}».",
            )
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
            return
        text, markup, ui_state = await _build_transfer_confirm_view(key_row, to_user)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "transfer_send":
        try:
            res = await request_transfer(user["id"], int(act["key_id"]), int(act["to_user_id"]))
            notice = f"Передача «{res['key_name']}» отправлена → {_short_name(res['to_name'])}."
        except BusinessError as exc:
            notice = str(exc)
        text, markup, ui_state = await _build_home_view(user, notice=notice)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    if atype == "tx_resp":
        tx_id = int(act["tx_id"])
        decision = str(act.get("decision") or "")
        try:
            if decision == "cancel":
                res = await cancel_transfer(tx_id, user["id"])
                notice = (
                    f"Запрос на «{res['key_name']}» отменён."
                    if res.get("initiated_by") == "recipient"
                    else f"Передача «{res['key_name']}» отменена."
                )
            else:
                accept = decision == "accept"
                res = await respond_transfer(tx_id, user["id"], accept=accept)
                if res.get("initiated_by") == "recipient":
                    notice = (
                        f"Ключ «{res['key_name']}» передан → {_short_name(res['to_name'])}."
                        if accept
                        else f"Запрос на «{res['key_name']}» отклонён."
                    )
                else:
                    notice = (
                        f"Ключ «{res['key_name']}» принят."
                        if accept
                        else f"Передача «{res['key_name']}» отклонена."
                    )
        except BusinessError as exc:
            notice = str(exc)
        text, markup, ui_state = await _build_home_view(user, notice=notice)
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)
        return

    text, markup, ui_state = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=delete_trigger)


@router.message(Command("myid"))
async def cmd_myid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(
        f"🆔 <b>Ваш Telegram ID:</b> <code>{message.from_user.id}</code>\n"
        f"💬 <b>Chat ID этого чата:</b> <code>{message.chat.id}</code>",
        parse_mode="HTML",
    )


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return
    tg_id = message.from_user.id
    username = message.from_user.username

    if command.args:
        try:
            user = await bind_user_by_code(tg_id, username, command.args)
            if user["role"] == "admin":
                await message.answer(
                    _admin_web_panel_text(user),
                    parse_mode="HTML",
                    reply_markup=ReplyKeyboardRemove(),
                )
                return
            text, markup, ui_state = await _build_home_view(user, notice="Аккаунт успешно привязан!")
            await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=False)
            return
        except BusinessError as exc:
            await message.answer(f"⚠️ {html.escape(str(exc))}", parse_mode="HTML")
            return

    user = await _resolve_user_or_deny(tg_id, username)
    if not user:
        await message.answer(
            "🔒 <b>Доступ пока не настроен</b>\n\n"
            "Ваш Telegram ещё не привязан к профилю сотрудника в RoomFlow.\n\n"
            f"• Передайте администратору ваш ID: <code>{tg_id}</code>\n"
            "• Или отправьте сюда 6-значный код привязки от администратора.",
            parse_mode="HTML",
        )
        return

    if user["role"] == "admin":
        await message.answer(
            _admin_web_panel_text(user),
            parse_mode="HTML",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    text, markup, ui_state = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=False)


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    if not message.from_user:
        return
    user = await _resolve_user_or_deny(message.from_user.id, message.from_user.username)
    if not user:
        await message.answer(
            "🔒 Ваш Telegram ещё не привязан. Отправьте 6-значный код от администратора.",
            parse_mode="HTML",
        )
        return
    if user["role"] == "admin":
        await message.answer(
            _admin_web_panel_text(user),
            parse_mode="HTML",
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    text, markup, ui_state = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=True)


@router.message(F.text.regexp(r"^[A-Za-z0-9]{6}$"))
async def msg_bind_code(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    existing = await get_user_by_telegram(message.from_user.id, message.from_user.username)
    if existing:
        if existing["role"] == "teacher" and existing["is_active"]:
            text, markup, ui_state = await _build_home_view(existing)
            await _send_live_menu(message, existing, text, markup, ui_state, delete_trigger=True)
        return
    try:
        user = await bind_user_by_code(message.from_user.id, message.from_user.username, message.text)
        if user["role"] == "admin":
            await message.answer(
                _admin_web_panel_text(user),
                parse_mode="HTML",
                reply_markup=ReplyKeyboardRemove(),
            )
            return
        text, markup, ui_state = await _build_home_view(user, notice="Аккаунт успешно привязан!")
        await _send_live_menu(message, user, text, markup, ui_state, delete_trigger=False)
    except BusinessError as exc:
        await message.answer(f"⚠️ {html.escape(str(exc))}", parse_mode="HTML")


@router.message(F.text & ~F.text.startswith("/"))
async def msg_keyboard_or_text(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    user = await _resolve_user_or_deny(message.from_user.id, message.from_user.username)
    if not user:
        return
    if user["role"] == "admin":
        await message.answer(
            _admin_web_panel_text(user),
            parse_mode="HTML",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    btn_text = message.text.strip()
    ui_state = await get_user_bot_ui_state(user["id"]) or {}
    buttons_map = ui_state.get("buttons") if isinstance(ui_state.get("buttons"), dict) else {}

    act = buttons_map.get(btn_text)
    if isinstance(act, dict):
        await _dispatch_teacher_action(message, user, act, delete_trigger=True)
        return

    # Safe fallbacks for persistent main buttons even if keyboard state was refreshed
    if btn_text.startswith(("🔑 Мои ключи", "🏠 В главное меню", "🔄 Обновить")):
        await _dispatch_teacher_action(message, user, {"type": "home"}, delete_trigger=True)
        return
    if btn_text.startswith("🗝 Взять"):
        await _dispatch_teacher_action(
            message,
            user,
            {"type": "browse", "mode": "take", "flt": "free", "page": 1},
            delete_trigger=True,
        )
        return
    if btn_text.startswith("📍 Где"):
        await _dispatch_teacher_action(
            message,
            user,
            {"type": "browse", "mode": "browse", "flt": "busy", "page": 1},
            delete_trigger=True,
        )
        return
    if btn_text.startswith("📥 "):
        await _dispatch_teacher_action(message, user, {"type": "incoming"}, delete_trigger=True)
        return

    await _dispatch_teacher_action(message, user, {"type": "home"}, delete_trigger=True)


# Compatibility handlers for urgent push DM inline buttons and any older inline messages


@router.callback_query(NoopCB.filter())
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(MenuCB.filter())
async def cb_menu(callback: CallbackQuery, callback_data: MenuCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Ваш аккаунт не активен или не привязан.", show_alert=True)
        return
    if user["role"] == "admin":
        await callback.answer("Управление администратора перенесено в веб-панель RoomFlow.", show_alert=True)
        return

    action = callback_data.action
    if action == "wait_return_info":
        await callback.answer(
            "Передайте ключ админу или на вахту — заявка ждёт подтверждения.",
            show_alert=True,
        )
        return
    if action == "incoming":
        text, markup, ui_state = await _build_incoming_transfers_view(user)
    else:
        text, markup, ui_state = await _build_home_view(user)

    await _try_delete_message(callback.message)
    await _send_live_menu(callback.message, user, text, markup, ui_state, delete_trigger=False)
    await callback.answer()


@router.callback_query(KeysPageCB.filter())
async def cb_keys_page(callback: CallbackQuery, callback_data: KeysPageCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    await _try_delete_message(callback.message)
    await _dispatch_teacher_action(
        callback.message,
        user,
        {"type": "browse", "mode": callback_data.mode, "flt": callback_data.flt, "page": callback_data.page},
        delete_trigger=False,
    )
    await callback.answer()


@router.callback_query(KeyActionCB.filter())
async def cb_key_action(callback: CallbackQuery, callback_data: KeyActionCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    act = callback_data.action
    if act == "manage":
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "manage_key", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act == "pickup_prompt":
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "key_prompt", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act in ("pickup", "pickup_confirm"):
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "pickup_confirm", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act == "ask_send":
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "ask_send", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act == "transfer_pick":
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "transfer_pick", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act == "return_confirm":
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "return_confirm", "key_id": callback_data.key_id},
            delete_trigger=False,
        )
        await callback.answer()
        return
    if act in ("return_req", "ret_admin", "ret_guard", "ret_keybox"):
        place_map = {
            "return_req": "admin",
            "ret_admin": "admin",
            "ret_guard": "guard",
            "ret_keybox": "keybox",
        }
        await _try_delete_message(callback.message)
        await _dispatch_teacher_action(
            callback.message,
            user,
            {"type": "do_return", "key_id": callback_data.key_id, "place": place_map[act]},
            delete_trigger=False,
        )
        await callback.answer()


@router.callback_query(TransferRespCB.filter())
async def cb_transfer_response(callback: CallbackQuery, callback_data: TransferRespCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    decision = callback_data.decision
    try:
        if decision == "cancel":
            res = await cancel_transfer(callback_data.tx_id, user["id"])
            lbl = (
                f"Запрос на «{res['key_name']}» отменён"
                if res.get("initiated_by") == "recipient"
                else f"Передача «{res['key_name']}» отменена"
            )
        else:
            accept = decision == "accept"
            res = await respond_transfer(callback_data.tx_id, user["id"], accept=accept)
            if res.get("initiated_by") == "recipient":
                lbl = (
                    f"Ключ «{res['key_name']}» передан → {_short_name(res['to_name'])}"
                    if accept
                    else f"Запрос на «{res['key_name']}» отклонён"
                )
            else:
                lbl = (
                    f"Ключ «{res['key_name']}» принят"
                    if accept
                    else f"Передача «{res['key_name']}» отклонена"
                )
        await callback.answer(lbl, show_alert=False)
        await _try_delete_message(callback.message)
        text, markup, ui_state = await _build_home_view(user, notice=lbl + ".")
        await _send_live_menu(callback.message, user, text, markup, ui_state, delete_trigger=False)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)


@router.callback_query()
async def cb_fallback_legacy(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if user and user["role"] == "admin":
        await callback.answer("Управление администратора перенесено в веб-панель RoomFlow.", show_alert=True)
        return
    if user and user["role"] == "teacher":
        await _try_delete_message(callback.message)
        text, markup, ui_state = await _build_home_view(user, notice="Меню обновлено")
        await _send_live_menu(callback.message, user, text, markup, ui_state, delete_trigger=False)
        await callback.answer("Меню обновлено", show_alert=False)
        return
    await callback.answer("Ваш аккаунт не привязан.", show_alert=True)
