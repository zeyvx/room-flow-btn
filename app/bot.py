from __future__ import annotations

import html
import logging
import math
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.filters.callback_data import CallbackData
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.db import format_short_time
from app.services import (
    BusinessError,
    bind_user_by_code,
    cancel_transfer,
    get_teacher_active_state,
    get_user_by_telegram,
    list_active_colleagues,
    list_keys_with_holders,
    list_pending_returns,
    pickup_key,
    request_return,
    request_transfer,
    respond_transfer,
    resolve_return,
)

logger = logging.getLogger("roomflow.bot")

KEYS_PER_PAGE = 6
TEACHERS_PER_PAGE = 6
ADMIN_KEYS_PER_PAGE = 6


class MenuCB(CallbackData, prefix="menu"):
    action: str


class KeysPageCB(CallbackData, prefix="kpage"):
    mode: str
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


class TransferRespCB(CallbackData, prefix="txresp"):
    tx_id: int
    decision: str


class ReturnAdminCB(CallbackData, prefix="retadm"):
    ret_id: int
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


async def _build_home_view(user: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    active_key = state["active_key"]
    outgoing = state["outgoing_transfer"]
    pending_ret = state["pending_return"]
    incoming = state["incoming_transfers"]

    lines = [
        "🔑 <b>RoomFlow — Учёт ключей</b>",
        "━━━━━━━━━━━━━━━",
        f"👤 <b>{html.escape(user['full_name'])}</b>",
    ]
    if user["role"] == "admin":
        lines.append("🛡 <i>Роль: Администратор</i>")

    builder = InlineKeyboardBuilder()

    if active_key:
        lines.append("")
        lines.append(f"🏷 <b>Ваш ключ:</b> <code>{html.escape(active_key['name'])}</code>")
        lines.append(f"⏱ <b>Взят:</b> <code>{html.escape(format_short_time(active_key['issued_at']))}</code>")

        if pending_ret:
            lines.append("⏳ <b>Статус:</b> ожидает подтверждения возврата администратором")
        elif outgoing:
            lines.append(
                f"⏳ <b>Передача:</b> ожидается подтверждение от <b>{html.escape(outgoing['to_name'])}</b>"
            )
            builder.button(
                text="❌ Отменить передачу",
                callback_data=TransferRespCB(tx_id=outgoing["id"], decision="cancel"),
            )
        else:
            builder.button(
                text="🤝 Передать коллеге",
                callback_data=KeyActionCB(key_id=active_key["id"], action="transfer_pick"),
            )
            builder.button(
                text="↩️ Сдать ключ админу",
                callback_data=KeyActionCB(key_id=active_key["id"], action="return_req"),
            )
            builder.adjust(2)

        builder.row(
            InlineKeyboardButton(
                text="🔑 Взять новый ключ",
                callback_data=MenuCB(action="blocked_take").pack(),
            )
        )
    else:
        lines.append("")
        lines.append("📦 <b>Ключ на руках:</b> <i>нет</i>")
        builder.row(
            InlineKeyboardButton(
                text="🔑 Взять ключ",
                callback_data=KeysPageCB(mode="take", page=1).pack(),
            )
        )

    incoming_label = f"🔄 Входящие передачи ({len(incoming)})" if incoming else "🔄 Входящие передачи"
    builder.row(
        InlineKeyboardButton(
            text=incoming_label,
            callback_data=MenuCB(action="incoming").pack(),
        )
    )

    if user["role"] == "admin":
        pending_returns = await list_pending_returns()
        ret_label = (
            f"⏳ Заявки на возврат ({len(pending_returns)})"
            if pending_returns
            else "⏳ Заявки на возврат"
        )
        builder.row(
            InlineKeyboardButton(
                text="📋 Статус всех ключей",
                callback_data=KeysPageCB(mode="admin_status", page=1).pack(),
            ),
            InlineKeyboardButton(
                text=ret_label,
                callback_data=MenuCB(action="admin_returns").pack(),
            ),
        )

    return "\n".join(lines), builder.as_markup()


async def _build_take_keys_view(page: int) -> tuple[str, InlineKeyboardMarkup]:
    raw_keys = await list_keys_with_holders()
    keys = sorted(raw_keys, key=lambda k: (0 if k["status"] == "available" else 1, k["name"]))
    total_pages = max(1, math.ceil(len(keys) / KEYS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * KEYS_PER_PAGE
    chunk = keys[start : start + KEYS_PER_PAGE]

    available_count = sum(1 for k in keys if k["status"] == "available")
    text = (
        "🔑 <b>Выберите ключ</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"🟢 Свободных ключей: <b>{available_count}</b> из <b>{len(keys)}</b>\n"
        "<i>Нажмите на зелёный ключ, чтобы взять его. При нажатии на красный вы увидите, у кого он сейчас.</i>"
    )

    builder = InlineKeyboardBuilder()
    for k in chunk:
        if k["status"] == "available":
            lock = "🔒 " if k["access_level"] == "restricted" else ""
            label = f"🟢 {lock}{k['name']}"
        else:
            label = f"🔴 {k['name']}"
        builder.button(
            text=label,
            callback_data=KeyActionCB(key_id=k["id"], action="pickup"),
        )
    builder.adjust(2)

    nav_row: list[InlineKeyboardButton] = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(text="◀️ Назад", callback_data=KeysPageCB(mode="take", page=page - 1).pack())
        )
    nav_row.append(
        InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data=NoopCB(tag="page").pack())
    )
    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=KeysPageCB(mode="take", page=page + 1).pack())
        )
    builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_transfer_teachers_view(user: dict[str, Any], key_id: int, page: int) -> tuple[str, InlineKeyboardMarkup]:
    colleagues = await list_active_colleagues(exclude_user_id=user["id"])
    total_pages = max(1, math.ceil(len(colleagues) / TEACHERS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * TEACHERS_PER_PAGE
    chunk = colleagues[start : start + TEACHERS_PER_PAGE]

    text = (
        "🤝 <b>Передача ключа коллеге</b>\n"
        "━━━━━━━━━━━━━━━\n"
        "Выберите преподавателя, которому передаёте ключ.\n"
        "<i>После выбора коллега должен подтвердить получение в боте.</i>"
    )

    builder = InlineKeyboardBuilder()
    for c in chunk:
        if c["current_key_name"]:
            label = f"🔴 {_short_name(c['full_name'])} (уже с ключом)"
        else:
            label = f"🟢 {_short_name(c['full_name'])}"
        builder.row(
            InlineKeyboardButton(
                text=label,
                callback_data=TransferTargetCB(key_id=key_id, to_user_id=c["id"]).pack(),
            )
        )

    nav_row: list[InlineKeyboardButton] = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(
                text="◀️ Назад",
                callback_data=TeacherPageCB(key_id=key_id, page=page - 1).pack(),
            )
        )
    nav_row.append(InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data=NoopCB(tag="tpage").pack()))
    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(
                text="Вперёд ▶️",
                callback_data=TeacherPageCB(key_id=key_id, page=page + 1).pack(),
            )
        )
    builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_incoming_transfers_view(user: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    incoming = state["incoming_transfers"]
    builder = InlineKeyboardBuilder()

    if not incoming:
        text = (
            "🔄 <b>Входящие передачи</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "<i>Сейчас нет ожидающих запросов на передачу ключа.</i>"
        )
    else:
        lines = ["🔄 <b>Входящие передачи</b>", "━━━━━━━━━━━━━━━"]
        for tx in incoming:
            lines.append(
                f"🔑 <code>{html.escape(tx['key_name'])}</code> — от <b>{html.escape(tx['from_name'])}</b> "
                f"(<code>{html.escape(format_short_time(tx['created_at']))}</code>)"
            )
            builder.row(
                InlineKeyboardButton(
                    text=f"✅ Принять: {tx['key_name']}",
                    callback_data=TransferRespCB(tx_id=tx["id"], decision="accept").pack(),
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить",
                    callback_data=TransferRespCB(tx_id=tx["id"], decision="decline").pack(),
                ),
            )
        text = "\n".join(lines)

    builder.row(InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_admin_status_view(page: int) -> tuple[str, InlineKeyboardMarkup]:
    keys = await list_keys_with_holders()
    total_pages = max(1, math.ceil(len(keys) / ADMIN_KEYS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * ADMIN_KEYS_PER_PAGE
    chunk = keys[start : start + ADMIN_KEYS_PER_PAGE]

    issued_cnt = sum(1 for k in keys if k["status"] == "issued")
    pending_ret_cnt = sum(1 for k in keys if k["status"] == "pending_return")
    avail_cnt = sum(1 for k in keys if k["status"] == "available")

    lines = [
        "📋 <b>Статус всех ключей (Админ)</b>",
        "━━━━━━━━━━━━━━━",
        f"🟢 Свободно: <b>{avail_cnt}</b> · 🔴 Выдано: <b>{issued_cnt}</b> · 🟡 Ожидают возврата: <b>{pending_ret_cnt}</b>",
        "",
    ]

    for k in chunk:
        if k["status"] == "available":
            lines.append(f"🟢 <code>{html.escape(k['name'])}</code> — <i>доступно</i>")
        elif k["status"] == "pending_return":
            holder = html.escape(k["holder_name"] or "—")
            lines.append(
                f"🟡 <code>{html.escape(k['name'])}</code> — <b>{holder}</b> (<i>ожидает подтверждения возврата</i>)"
            )
        else:
            holder = html.escape(k["holder_name"] or "—")
            since = html.escape(format_short_time(k["issued_at"]))
            lines.append(f"🔴 <code>{html.escape(k['name'])}</code> — <b>{holder}</b> (с <code>{since}</code>)")

    builder = InlineKeyboardBuilder()
    nav_row: list[InlineKeyboardButton] = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(
                text="◀️ Назад",
                callback_data=KeysPageCB(mode="admin_status", page=page - 1).pack(),
            )
        )
    nav_row.append(InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data=NoopCB(tag="adm").pack()))
    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(
                text="Вперёд ▶️",
                callback_data=KeysPageCB(mode="admin_status", page=page + 1).pack(),
            )
        )
    builder.row(*nav_row)
    builder.row(
        InlineKeyboardButton(text="🔄 Обновить", callback_data=KeysPageCB(mode="admin_status", page=page).pack()),
        InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()),
    )
    return "\n".join(lines), builder.as_markup()


async def _build_admin_returns_view() -> tuple[str, InlineKeyboardMarkup]:
    pending = await list_pending_returns()
    builder = InlineKeyboardBuilder()

    if not pending:
        text = (
            "⏳ <b>Заявки на возврат</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "<i>Активных заявок на подтверждение возврата сейчас нет.</i>"
        )
    else:
        lines = ["⏳ <b>Заявки на возврат ключей</b>", "━━━━━━━━━━━━━━━"]
        for rr in pending:
            lines.append(
                f"📥 <code>{html.escape(rr['key_name'])}</code> — сдаёт <b>{html.escape(rr['holder_name'])}</b> "
                f"(<code>{html.escape(format_short_time(rr['created_at']))}</code>)"
            )
            builder.row(
                InlineKeyboardButton(
                    text=f"✅ Принять: {rr['key_name']}",
                    callback_data=ReturnAdminCB(ret_id=rr["id"], decision="confirm").pack(),
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить",
                    callback_data=ReturnAdminCB(ret_id=rr["id"], decision="reject").pack(),
                ),
            )
        text = "\n".join(lines)

    builder.row(InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _resolve_user_or_deny(tg_user_id: int, username: str | None) -> dict[str, Any] | None:
    user = await get_user_by_telegram(tg_user_id, username)
    if user and user["is_active"]:
        return user
    return None


@router.message(Command("myid"))
async def cmd_myid(message: Message) -> None:
    if not message.from_user:
        return
    await message.answer(
        f"Ваш Telegram ID: <code>{message.from_user.id}</code>\n"
        f"Chat ID этого чата: <code>{message.chat.id}</code>",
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
            text, markup = await _build_home_view(user)
            await message.answer(text, parse_mode="HTML", reply_markup=markup)
            return
        except BusinessError as exc:
            await message.answer(f"⚠️ {html.escape(str(exc))}", parse_mode="HTML")
            return

    user = await _resolve_user_or_deny(tg_id, username)
    if not user:
        await message.answer(
            "🔒 <b>Доступ не настроен</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "Ваш Telegram-аккаунт пока не привязан к списку преподавателей RoomFlow.\n\n"
            f"Передайте администратору ваш ID: <code>{tg_id}</code>\n"
            "Или введите команду привязки с кодом от администратора:\n"
            "<code>/start ВАШ_КОД</code>",
            parse_mode="HTML",
        )
        return

    text, markup = await _build_home_view(user)
    await message.answer(text, parse_mode="HTML", reply_markup=markup)


@router.message(F.text.regexp(r"^[A-Z0-9]{6}$"))
async def msg_bind_code(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    existing = await get_user_by_telegram(message.from_user.id, message.from_user.username)
    if existing:
        return
    try:
        user = await bind_user_by_code(message.from_user.id, message.from_user.username, message.text)
        text, markup = await _build_home_view(user)
        await message.answer(text, parse_mode="HTML", reply_markup=markup)
    except BusinessError:
        pass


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

    action = callback_data.action
    if action == "blocked_take":
        state = await get_teacher_active_state(user["id"])
        key_name = state["active_key"]["name"] if state["active_key"] else ""
        await callback.answer(
            f"У вас уже на руках ключ «{key_name}». Сначала передайте его коллеге или сдайте администратору.",
            show_alert=True,
        )
        return

    if action == "home":
        text, markup = await _build_home_view(user)
    elif action == "incoming":
        text, markup = await _build_incoming_transfers_view(user)
    elif action == "admin_status":
        if user["role"] != "admin":
            await callback.answer("Раздел «Статус всех ключей» доступен только администратору.", show_alert=True)
            return
        text, markup = await _build_admin_status_view(page=1)
    elif action == "admin_returns":
        if user["role"] != "admin":
            await callback.answer("Доступно только администратору.", show_alert=True)
            return
        text, markup = await _build_admin_returns_view()
    else:
        text, markup = await _build_home_view(user)

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    await callback.answer()


@router.callback_query(KeysPageCB.filter())
async def cb_keys_page(callback: CallbackQuery, callback_data: KeysPageCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    if callback_data.mode == "admin_status":
        if user["role"] != "admin":
            await callback.answer("Раздел «Статус всех ключей» доступен только администратору.", show_alert=True)
            return
        text, markup = await _build_admin_status_view(callback_data.page)
    else:
        state = await get_teacher_active_state(user["id"])
        if state["active_key"]:
            await callback.answer(
                f"У вас уже на руках ключ «{state['active_key']['name']}». Сначала передайте его или сдайте админу.",
                show_alert=True,
            )
            return
        text, markup = await _build_take_keys_view(callback_data.page)

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    await callback.answer()


@router.callback_query(KeyActionCB.filter())
async def cb_key_action(callback: CallbackQuery, callback_data: KeyActionCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    act = callback_data.action
    if act == "pickup":
        try:
            res = await pickup_key(user["id"], callback_data.key_id)
            await callback.answer(f"Вы взяли ключ «{res['key_name']}».", show_alert=False)
            text, markup = await _build_home_view(user)
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return

    if act == "transfer_pick":
        text, markup = await _build_transfer_teachers_view(user, callback_data.key_id, page=1)
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        await callback.answer()
        return

    if act == "return_req":
        try:
            res = await request_return(user["id"], callback_data.key_id)
            await callback.answer(
                f"Запрос на возврат ключа «{res['key_name']}» отправлен администратору.",
                show_alert=True,
            )
            text, markup = await _build_home_view(user)
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return


@router.callback_query(TeacherPageCB.filter())
async def cb_teacher_page(callback: CallbackQuery, callback_data: TeacherPageCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return
    text, markup = await _build_transfer_teachers_view(user, callback_data.key_id, callback_data.page)
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    await callback.answer()


@router.callback_query(TransferTargetCB.filter())
async def cb_transfer_target(callback: CallbackQuery, callback_data: TransferTargetCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    try:
        res = await request_transfer(user["id"], callback_data.key_id, callback_data.to_user_id)
        await callback.answer(
            f"Запрос отправлен преподавателю {res['to_name']}. Ожидается подтверждение.",
            show_alert=True,
        )
        text, markup = await _build_home_view(user)
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)


@router.callback_query(TransferRespCB.filter())
async def cb_transfer_response(callback: CallbackQuery, callback_data: TransferRespCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    decision = callback_data.decision
    try:
        if decision == "cancel":
            res = await cancel_transfer(callback_data.tx_id, user["id"])
            await callback.answer(f"Передача ключа «{res['key_name']}» отменена.", show_alert=False)
            text, markup = await _build_home_view(user)
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        elif decision in ("accept", "decline"):
            accept = decision == "accept"
            res = await respond_transfer(callback_data.tx_id, user["id"], accept=accept)
            msg = (
                f"Вы подтвердили получение ключа «{res['key_name']}»."
                if accept
                else f"Вы отклонили передачу ключа «{res['key_name']}»."
            )
            await callback.answer(msg, show_alert=True)
            text, markup = await _build_home_view(user)
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)


@router.callback_query(ReturnAdminCB.filter())
async def cb_return_admin(callback: CallbackQuery, callback_data: ReturnAdminCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] != "admin":
        await callback.answer("Подтвердить или отклонить возврат может только администратор.", show_alert=True)
        return

    confirm = callback_data.decision == "confirm"
    try:
        res = await resolve_return(
            return_id=callback_data.ret_id,
            confirm=confirm,
            admin_user_id=user["id"],
            admin_label=user["full_name"],
        )
        status_label = "✅ Возврат подтверждён" if confirm else "❌ Возврат отклонён"
        await callback.answer(f"{status_label}: «{res['key_name']}»", show_alert=True)

        # If clicked inside admin notification message, replace inline buttons cleanly
        if "ЗАПРОС НА ВОЗВРАТ КЛЮЧА" in (callback.message.text or ""):
            resolved_html = (
                f"{'✅' if confirm else '❌'} <b>{'ВОЗВРАТ ПОДТВЕРЖДЁН' if confirm else 'ВОЗВРАТ ОТКЛОНЁН'}</b>\n"
                "━━━━━━━━━━━━━━━\n"
                f"<b>Ключ:</b> <code>{html.escape(res['key_name'])}</code>\n"
                f"<b>Преподаватель:</b> {html.escape(res['holder_name'])}\n"
                f"<b>Обработал:</b> {html.escape(user['full_name'])}"
            )
            await callback.message.edit_text(resolved_html, parse_mode="HTML")
        else:
            text, markup = await _build_admin_returns_view()
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)
