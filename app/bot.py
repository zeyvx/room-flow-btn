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
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.db import format_elapsed_short, format_short_time
from app.services import (
    BusinessError,
    bind_user_by_code,
    cancel_transfer,
    get_key_by_id,
    get_settings_dict,
    get_teacher_active_state,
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
    set_user_menu_msg_id,
)

logger = logging.getLogger("roomflow.bot")

KEYS_PER_PAGE_GRID = 8
KEYS_PER_PAGE_LIST = 6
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


async def _safe_edit(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Message | None:
    try:
        edited = await message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
        return edited if isinstance(edited, Message) else message
    except TelegramBadRequest as exc:
        low = str(exc).lower()
        if "message is not modified" in low:
            return message
        if "message to edit not found" in low or "message can't be edited" in low:
            return await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)
        raise


async def _send_live_menu(
    message: Message,
    user: dict[str, Any],
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    old_msg_id = user.get("last_menu_msg_id")
    if old_msg_id and message.bot:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=int(old_msg_id))
        except TelegramBadRequest:
            pass
    sent = await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)
    await set_user_menu_msg_id(user["id"], sent.message_id)


async def _edit_live_menu(
    callback: CallbackQuery,
    user: dict[str, Any],
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    if not callback.message:
        return
    resulting = await _safe_edit(callback.message, text, reply_markup=reply_markup)
    target_id = resulting.message_id if resulting else callback.message.message_id
    if user.get("last_menu_msg_id") != target_id:
        await set_user_menu_msg_id(user["id"], target_id)


async def _build_home_view(user: dict[str, Any], notice: str | None = None) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    all_keys = await list_keys_with_holders()
    free_count = sum(1 for k in all_keys if k["status"] == "available")

    held_keys = state["held_keys"]
    self_picked_count = state["self_picked_count"]
    incoming = state["incoming_transfers"]

    lines = [
        f"🔑 <b>Мои ключи</b> · {html.escape(_short_name(user['full_name']))}",
    ]

    if notice:
        lines.append(f"✅ <i>{html.escape(notice)}</i>")

    builder = InlineKeyboardBuilder()

    if held_keys:
        lines.append("")
        for idx, k in enumerate(held_keys, start=1):
            lock_tag = " 🔒" if k.get("access_level") == "restricted" else ""
            since = format_short_time(k["issued_at"])
            elapsed = format_elapsed_short(k["issued_at"])
            elapsed_part = f" ({elapsed})" if elapsed else ""
            prefix = f"{idx}. " if len(held_keys) > 1 else "• "

            if k.get("pending_return"):
                place = (k["pending_return"].get("return_place") or "admin")
                place_short = {"guard": "на вахте", "keybox": "в ключнице"}.get(place, "у админа")
                status_part = f" · ⏳ {place_short}"
            elif k.get("incoming_key_request"):
                ask_short = _short_name(k["incoming_key_request"]["to_name"])
                status_part = f" · 🙋 просит {html.escape(ask_short)}"
            elif k.get("outgoing_transfer"):
                to_short = _short_name(k["outgoing_transfer"]["to_name"])
                status_part = f" · ⏳ → {html.escape(to_short)}"
            else:
                status_part = ""

            lines.append(
                f"{prefix}<code>{html.escape(k['name'])}</code>{lock_tag} · <code>{html.escape(since)}</code>{elapsed_part}{status_part}"
            )

        if len(held_keys) == 1:
            k = held_keys[0]
            if k.get("pending_return"):
                place = (k["pending_return"].get("return_place") or "admin")
                place_short = {"guard": "на вахте", "keybox": "в ключнице"}.get(place, "у админа")
                builder.row(
                    InlineKeyboardButton(
                        text=f"⏳ {k['name']} ({place_short})",
                        callback_data=MenuCB(action="wait_return_info").pack(),
                    )
                )
            elif k.get("incoming_key_request"):
                ask = k["incoming_key_request"]
                builder.row(
                    InlineKeyboardButton(
                        text=f"✅ Передать ({_short_name(ask['to_name'])})",
                        callback_data=TransferRespCB(tx_id=ask["id"], decision="accept").pack(),
                    ),
                    InlineKeyboardButton(
                        text="❌ Отказать",
                        callback_data=TransferRespCB(tx_id=ask["id"], decision="decline").pack(),
                    ),
                )
                builder.row(
                    InlineKeyboardButton(
                        text="↩️ Сдать",
                        callback_data=KeyActionCB(key_id=k["id"], action="return_confirm").pack(),
                    )
                )
            elif k.get("outgoing_transfer"):
                tx = k["outgoing_transfer"]
                builder.row(
                    InlineKeyboardButton(
                        text=f"❌ Отменить передачу → {_short_name(tx['to_name'])}",
                        callback_data=TransferRespCB(tx_id=tx["id"], decision="cancel").pack(),
                    )
                )
            else:
                builder.row(
                    InlineKeyboardButton(
                        text="🤝 Передать",
                        callback_data=KeyActionCB(key_id=k["id"], action="transfer_pick").pack(),
                    ),
                    InlineKeyboardButton(
                        text="↩️ Сдать",
                        callback_data=KeyActionCB(key_id=k["id"], action="return_confirm").pack(),
                    ),
                )
        else:
            for k in held_keys:
                if k.get("pending_return"):
                    btn_text = f"⏳ {k['name']} · возврат"
                elif k.get("incoming_key_request"):
                    ask_short = _short_name(k["incoming_key_request"]["to_name"])
                    btn_text = f"🙋 {k['name']} · просит {ask_short}"
                elif k.get("outgoing_transfer"):
                    to_short = _short_name(k["outgoing_transfer"]["to_name"])
                    btn_text = f"⏳ {k['name']} → {to_short}"
                else:
                    btn_text = f"🔑 {k['name']}"
                builder.row(
                    InlineKeyboardButton(
                        text=btn_text,
                        callback_data=KeyActionCB(key_id=k["id"], action="manage").pack(),
                    )
                )
    else:
        lines.extend(["", "<i>Ключей на руках нет</i>"])

    outgoing_asks = state.get("outgoing_key_requests") or []
    if outgoing_asks:
        lines.append("")
        for req in outgoing_asks[:2]:
            lines.append(
                f"🙋 <b>Попросили:</b> <code>{html.escape(req['key_name'])}</code> у <b>{html.escape(_short_name(req['from_name']))}</b>"
            )
            builder.row(
                InlineKeyboardButton(
                    text=f"❌ Отменить запрос ({req['key_name']})",
                    callback_data=TransferRespCB(tx_id=req["id"], decision="cancel").pack(),
                )
            )

    if self_picked_count == 0:
        free_suffix = f" ({free_count})" if free_count > 0 else " (нет)"
        builder.row(
            InlineKeyboardButton(
                text=f"🔑 Взять ключ{free_suffix}",
                callback_data=KeysPageCB(mode="take", flt="free", page=1).pack(),
            )
        )

    if len(incoming) == 1:
        tx = incoming[0]
        lock_tag = " 🔒" if tx.get("key_access_level") == "restricted" else ""
        lines.extend(
            [
                "",
                f"📥 <b>Передают:</b> <code>{html.escape(tx['key_name'])}</code>{lock_tag} от <b>{html.escape(_short_name(tx['from_name']))}</b>",
            ]
        )
        builder.row(
            InlineKeyboardButton(
                text=f"✅ Принять {tx['key_name']}",
                callback_data=TransferRespCB(tx_id=tx["id"], decision="accept").pack(),
            ),
            InlineKeyboardButton(
                text="❌ Откл.",
                callback_data=TransferRespCB(tx_id=tx["id"], decision="decline").pack(),
            ),
        )
        builder.row(
            InlineKeyboardButton(
                text="📋 Где ключи?",
                callback_data=KeysPageCB(mode="browse", flt="busy", page=1).pack(),
            ),
            InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data=MenuCB(action="home").pack(),
            ),
        )
    elif len(incoming) > 1:
        lines.append("")
        lines.append(f"📥 <b>Входящие ({len(incoming)}):</b>")
        for tx in incoming[:3]:
            lines.append(
                f"• <code>{html.escape(tx['key_name'])}</code> от {html.escape(_short_name(tx['from_name']))}"
            )
        builder.row(
            InlineKeyboardButton(
                text=f"📥 Входящие ({len(incoming)})",
                callback_data=MenuCB(action="incoming").pack(),
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="📋 Где ключи?",
                callback_data=KeysPageCB(mode="browse", flt="busy", page=1).pack(),
            ),
            InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data=MenuCB(action="home").pack(),
            ),
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="📋 Где ключи?",
                callback_data=KeysPageCB(mode="browse", flt="busy", page=1).pack(),
            ),
            InlineKeyboardButton(
                text="📥 Входящие",
                callback_data=MenuCB(action="incoming").pack(),
            ),
            InlineKeyboardButton(
                text="🔄",
                callback_data=MenuCB(action="home").pack(),
            ),
        )

    return "\n".join(lines), builder.as_markup()


async def _build_key_manage_view(user: dict[str, Any], key_id: int) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    target_key = next((k for k in state["held_keys"] if k["id"] == key_id), None)
    if not target_key:
        return await _build_home_view(user)

    via_label = "взят лично" if target_key.get("acquired_via", "pickup") == "pickup" else "от коллеги"
    since = format_short_time(target_key["issued_at"])
    elapsed = format_elapsed_short(target_key["issued_at"])
    elapsed_part = f" ({elapsed})" if elapsed else ""
    lock_tag = " 🔒" if target_key.get("access_level") == "restricted" else ""

    lines = [
        f"🔑 <b>{html.escape(target_key['name'])}</b>{lock_tag}",
        f"🕒 С <code>{html.escape(since)}</code>{elapsed_part} · {via_label}",
    ]

    builder = InlineKeyboardBuilder()
    if target_key.get("pending_return"):
        place_txt = return_place_label(target_key["pending_return"].get("return_place"))
        lines.append(f"⏳ Ожидает проверки ({html.escape(place_txt)})")
    elif target_key.get("incoming_key_request"):
        ask = target_key["incoming_key_request"]
        lines.append(f"🙋 Просит: <b>{html.escape(_short_name(ask['to_name']))}</b>")
        builder.row(
            InlineKeyboardButton(
                text="✅ Передать",
                callback_data=TransferRespCB(tx_id=ask["id"], decision="accept").pack(),
            ),
            InlineKeyboardButton(
                text="❌ Отказать",
                callback_data=TransferRespCB(tx_id=ask["id"], decision="decline").pack(),
            ),
        )
        builder.row(
            InlineKeyboardButton(
                text="↩️ Сдать",
                callback_data=KeyActionCB(key_id=key_id, action="return_confirm").pack(),
            )
        )
    elif target_key.get("outgoing_transfer"):
        tx = target_key["outgoing_transfer"]
        lines.append(f"⏳ Передаётся → <b>{html.escape(_short_name(tx['to_name']))}</b>")
        builder.row(
            InlineKeyboardButton(
                text="❌ Отменить передачу",
                callback_data=TransferRespCB(tx_id=tx["id"], decision="cancel").pack(),
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="🤝 Передать",
                callback_data=KeyActionCB(key_id=key_id, action="transfer_pick").pack(),
            ),
            InlineKeyboardButton(
                text="↩️ Сдать",
                callback_data=KeyActionCB(key_id=key_id, action="return_confirm").pack(),
            ),
        )

    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="home").pack()))
    return "\n".join(lines), builder.as_markup()


async def _build_keys_browser_view(
    user: dict[str, Any],
    mode: str,
    flt: str,
    page: int,
    self_picked_count: int,
) -> tuple[str, InlineKeyboardMarkup]:
    raw_keys = await list_keys_with_holders()
    # Hide keys currently held by this teacher so "Где ключи" only shows other teachers' or free keys
    visible_keys = [k for k in raw_keys if k.get("current_holder_id") != user["id"]]
    free_keys = sorted([k for k in visible_keys if k["status"] == "available"], key=lambda k: k["name"])
    busy_keys = sorted([k for k in visible_keys if k["status"] != "available"], key=lambda k: k["name"])

    if flt == "free":
        keys = free_keys
        per_page = KEYS_PER_PAGE_GRID
    elif flt == "busy":
        keys = busy_keys
        per_page = KEYS_PER_PAGE_LIST
    else:
        keys = sorted(visible_keys, key=lambda k: (0 if k["status"] == "available" else 1, k["name"]))
        per_page = KEYS_PER_PAGE_LIST

    total_pages = max(1, math.ceil(len(keys) / per_page))
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    chunk = keys[start : start + per_page]

    can_take_own = self_picked_count == 0
    header = "🔑 <b>Взять ключ</b>" if (mode == "take" and can_take_own) else "📋 <b>Где ключи сейчас</b>"
    text = f"{header}  ·  🟢 {len(free_keys)}  ·  🟡 {len(busy_keys)}"

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'free' else ''}Свобод. ({len(free_keys)})",
            callback_data=KeysPageCB(mode=mode, flt="free", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'busy' else ''}У коллег ({len(busy_keys)})",
            callback_data=KeysPageCB(mode=mode, flt="busy", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'all' else ''}Все",
            callback_data=KeysPageCB(mode=mode, flt="all", page=1).pack(),
        ),
    )

    if not chunk:
        empty_label = "Свободных ключей нет" if flt == "free" else "У коллег сейчас нет ключей"
        builder.row(InlineKeyboardButton(text=empty_label, callback_data=NoopCB(tag="empty").pack()))
    elif flt == "free":
        item_buttons: list[InlineKeyboardButton] = []
        for k in chunk:
            restricted_blocked = k["access_level"] == "restricted" and not user.get("can_access_restricted")
            if restricted_blocked:
                label = f"🚫 🔒 {k['name']}"
            elif k["access_level"] == "restricted":
                label = f"🔒 {k['name']}"
            else:
                label = k["name"]
            item_buttons.append(
                InlineKeyboardButton(
                    text=label,
                    callback_data=KeyActionCB(key_id=k["id"], action="pickup_prompt").pack(),
                )
            )
        for i in range(0, len(item_buttons), 2):
            builder.row(*item_buttons[i : i + 2])
    else:
        for k in chunk:
            if k["status"] == "available":
                lock_tag = "🔒 " if k["access_level"] == "restricted" else ""
                label = f"🟢 {lock_tag}{k['name']}"
            else:
                holder_short = _short_name(k["holder_name"] or "Коллега")
                elapsed = format_elapsed_short(k["issued_at"])
                elapsed_txt = f" · {elapsed}" if elapsed else ""
                if (
                    k.get("pending_transfer_id")
                    and k.get("pending_transfer_initiated_by") == "recipient"
                    and k.get("pending_transfer_to_id") == user["id"]
                ):
                    icon = "🙋"
                elif k["status"] == "pending_return":
                    icon = "⏳"
                else:
                    icon = "🟡"
                label = f"{icon} {k['name']} · {holder_short}{elapsed_txt}"
            builder.row(
                InlineKeyboardButton(
                    text=label,
                    callback_data=KeyActionCB(key_id=k["id"], action="pickup_prompt").pack(),
                )
            )

    if total_pages > 1:
        nav_row: list[InlineKeyboardButton] = []
        if page > 1:
            nav_row.append(
                InlineKeyboardButton(
                    text="◀️",
                    callback_data=KeysPageCB(mode=mode, flt=flt, page=page - 1).pack(),
                )
            )
        nav_row.append(
            InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=NoopCB(tag="page").pack())
        )
        if page < total_pages:
            nav_row.append(
                InlineKeyboardButton(
                    text="▶️",
                    callback_data=KeysPageCB(mode=mode, flt=flt, page=page + 1).pack(),
                )
            )
        builder.row(*nav_row)

    builder.row(
        InlineKeyboardButton(
            text="🔄 Обновить",
            callback_data=KeysPageCB(mode=mode, flt=flt, page=page).pack(),
        ),
        InlineKeyboardButton(text="🏠 Меню", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_ask_key_confirm_view(key_row: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    holder = key_row.get("holder_name") or "Коллега"
    since = format_short_time(key_row.get("issued_at"))
    elapsed = format_elapsed_short(key_row.get("issued_at"))
    elapsed_part = f" ({elapsed})" if elapsed else ""
    lock_tag = " 🔒" if key_row.get("access_level") == "restricted" else ""
    no_tg_warn = (
        "\n⚠️ <i>У коллеги ещё не подключён Telegram-бот.</i>"
        if not key_row.get("holder_telegram_id")
        else ""
    )
    text = (
        f"🔑 <b>{html.escape(key_row['name'])}</b>{lock_tag}\n"
        f"👤 Сейчас у: <b>{html.escape(holder)}</b> · <code>{html.escape(since)}</code>{elapsed_part}\n\n"
        f"<b>Попросить ключ?</b>{no_tg_warn}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🙋 Попросить ключ",
            callback_data=KeyActionCB(key_id=key_row["id"], action="ask_send").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ К списку",
            callback_data=KeysPageCB(mode="browse", flt="busy", page=1).pack(),
        ),
        InlineKeyboardButton(text="🏠 Меню", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_pickup_confirm_view(key_row: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    lock_line = "\n🔒 <i>Спецключ</i>" if key_row["access_level"] == "restricted" else ""
    text = f"🔑 <b>Взять <code>{html.escape(key_row['name'])}</code>?</b>{lock_line}"
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"✅ Да, взять {key_row['name']}",
            callback_data=KeyActionCB(key_id=key_row["id"], action="pickup_confirm").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ К списку",
            callback_data=KeysPageCB(mode="take", flt="free", page=1).pack(),
        ),
        InlineKeyboardButton(text="🏠 Меню", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_return_confirm_view(key_row: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    settings = await get_settings_dict()
    require_confirm = settings.get("require_return_confirm", "1") != "0"
    elapsed = format_elapsed_short(key_row.get("issued_at"))
    elapsed_part = f" · {elapsed}" if elapsed else ""
    mode_note = "" if require_confirm else " <i>(освободится сразу)</i>"
    text = (
        f"↩️ <b>Сдать <code>{html.escape(key_row['name'])}</code></b>{elapsed_part}\n"
        f"Где оставили ключ?{mode_note}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="👤 У администратора",
            callback_data=KeyActionCB(key_id=key_row["id"], action="ret_admin").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🛡 На вахте / у охраны",
            callback_data=KeyActionCB(key_id=key_row["id"], action="ret_guard").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🗝 В ключнице",
            callback_data=KeyActionCB(key_id=key_row["id"], action="ret_keybox").pack(),
        )
    )
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_transfer_teachers_view(user: dict[str, Any], key_id: int, page: int) -> tuple[str, InlineKeyboardMarkup]:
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

    lock_note = " 🔒" if is_restricted else ""
    text = f"🤝 <b>Передать <code>{html.escape(key_name)}</code>{lock_note}</b>\nКому передать?"

    builder = InlineKeyboardBuilder()
    if not chunk:
        empty_msg = "Нет коллег со спецдопуском" if is_restricted else "Нет преподавателей"
        builder.row(InlineKeyboardButton(text=empty_msg, callback_data=NoopCB(tag="nocol").pack()))
        if is_restricted:
            builder.row(
                InlineKeyboardButton(
                    text="↩️ Сдать ключ",
                    callback_data=KeyActionCB(key_id=key_id, action="return_confirm").pack(),
                )
            )
    else:
        for c in chunk:
            cnt = int(c.get("held_keys_count") or 0)
            has_tg = c.get("telegram_id") is not None
            if not has_tg:
                label = f"⚠️ {_short_name(c['full_name'])} · без TG"
            elif cnt > 0:
                label = f"👤 {_short_name(c['full_name'])} · {cnt} кл."
            else:
                label = f"👤 {_short_name(c['full_name'])}"
            builder.row(
                InlineKeyboardButton(
                    text=label,
                    callback_data=TransferTargetCB(key_id=key_id, to_user_id=c["id"]).pack(),
                )
            )

    if total_pages > 1:
        nav_row: list[InlineKeyboardButton] = []
        if page > 1:
            nav_row.append(
                InlineKeyboardButton(
                    text="◀️",
                    callback_data=TeacherPageCB(key_id=key_id, page=page - 1).pack(),
                )
            )
        nav_row.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=NoopCB(tag="tpage").pack()))
        if page < total_pages:
            nav_row.append(
                InlineKeyboardButton(
                    text="▶️",
                    callback_data=TeacherPageCB(key_id=key_id, page=page + 1).pack(),
                )
            )
        builder.row(*nav_row)

    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_transfer_confirm_view(key_row: dict[str, Any], to_user: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    tg_warn = "\n⚠️ <i>Коллега ещё не в боте.</i>" if not to_user.get("telegram_id") else ""
    text = (
        f"🤝 <b>Передать <code>{html.escape(key_row['name'])}</code>?</b>\n"
        f"Кому: <b>{html.escape(to_user['full_name'])}</b>{tg_warn}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✅ Отправить передачу",
            callback_data=TransferConfirmCB(key_id=key_row["id"], to_user_id=to_user["id"]).pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Другой",
            callback_data=KeyActionCB(key_id=key_row["id"], action="transfer_pick").pack(),
        ),
        InlineKeyboardButton(text="🏠 Меню", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_incoming_transfers_view(user: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    incoming = state["incoming_transfers"]
    builder = InlineKeyboardBuilder()

    if not incoming:
        text = "📥 <b>Входящие передачи</b>\n\n<i>Ожидающих запросов нет.</i>"
    else:
        lines = [f"📥 <b>Входящие ({len(incoming)})</b>", ""]
        for idx, tx in enumerate(incoming, start=1):
            lock_tag = " 🔒" if tx.get("key_access_level") == "restricted" else ""
            elapsed = format_elapsed_short(tx["created_at"])
            time_note = elapsed or format_short_time(tx["created_at"])
            lines.append(
                f"{idx}. <code>{html.escape(tx['key_name'])}</code>{lock_tag} · от <b>{html.escape(_short_name(tx['from_name']))}</b> ({time_note})"
            )
            builder.row(
                InlineKeyboardButton(
                    text=f"✅ Принять {tx['key_name']}",
                    callback_data=TransferRespCB(tx_id=tx["id"], decision="accept").pack(),
                ),
                InlineKeyboardButton(
                    text="❌ Откл.",
                    callback_data=TransferRespCB(tx_id=tx["id"], decision="decline").pack(),
                ),
            )
        text = "\n".join(lines)

    builder.row(
        InlineKeyboardButton(text="🔄 Обновить", callback_data=MenuCB(action="incoming").pack()),
        InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="home").pack()),
    )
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
                await message.answer(_admin_web_panel_text(user), parse_mode="HTML")
                return
            text, markup = await _build_home_view(user, notice="Аккаунт успешно привязан!")
            await _send_live_menu(message, user, text, markup)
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
        await message.answer(_admin_web_panel_text(user), parse_mode="HTML")
        return

    text, markup = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup)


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
        await message.answer(_admin_web_panel_text(user), parse_mode="HTML")
        return
    await _try_delete_message(message)
    text, markup = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup)


@router.message(F.text.regexp(r"^[A-Za-z0-9]{6}$"))
async def msg_bind_code(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    existing = await get_user_by_telegram(message.from_user.id, message.from_user.username)
    if existing:
        if existing["role"] == "teacher" and existing["is_active"]:
            await _try_delete_message(message)
            text, markup = await _build_home_view(existing)
            await _send_live_menu(message, existing, text, markup)
        return
    try:
        user = await bind_user_by_code(message.from_user.id, message.from_user.username, message.text)
        if user["role"] == "admin":
            await message.answer(_admin_web_panel_text(user), parse_mode="HTML")
            return
        text, markup = await _build_home_view(user, notice="Аккаунт успешно привязан!")
        await _send_live_menu(message, user, text, markup)
    except BusinessError as exc:
        await message.answer(f"⚠️ {html.escape(str(exc))}", parse_mode="HTML")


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
        await _safe_edit(callback.message, _admin_web_panel_text(user), reply_markup=None)
        return

    action = callback_data.action
    if action == "wait_return_info":
        await callback.answer(
            "Передайте ключ админу или на вахту — заявка ждёт подтверждения.",
            show_alert=True,
        )
        return

    if action == "blocked_take":
        state = await get_teacher_active_state(user["id"])
        self_key = state["self_picked_key"]
        key_name = self_key["name"] if self_key else ""
        await callback.answer(
            f"Слот занят («{key_name}»). Второй ключ можно получить только по передаче.",
            show_alert=True,
        )
        return

    if action == "incoming":
        text, markup = await _build_incoming_transfers_view(user)
    else:
        text, markup = await _build_home_view(user)

    await _edit_live_menu(callback, user, text, markup)
    await callback.answer()


@router.callback_query(KeysPageCB.filter())
async def cb_keys_page(callback: CallbackQuery, callback_data: KeysPageCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    if user["role"] == "admin":
        await callback.answer("Управление администратора выполняется через веб-панель RoomFlow.", show_alert=True)
        await _safe_edit(callback.message, _admin_web_panel_text(user), reply_markup=None)
        return

    state = await get_teacher_active_state(user["id"])
    self_picked_count = state["self_picked_count"]

    if callback_data.mode == "take" and self_picked_count >= 1:
        self_key = state["self_picked_key"]
        await callback.answer(
            f"Вы уже взяли 1 ключ («{self_key['name']}»). Открыт режим просмотра, чтобы видеть кто где.",
            show_alert=False,
        )
        mode = "browse"
    else:
        mode = callback_data.mode
        await callback.answer()

    text, markup = await _build_keys_browser_view(
        user=user,
        mode=mode,
        flt=callback_data.flt,
        page=callback_data.page,
        self_picked_count=self_picked_count,
    )
    await _edit_live_menu(callback, user, text, markup)


@router.callback_query(KeyActionCB.filter())
async def cb_key_action(callback: CallbackQuery, callback_data: KeyActionCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    if user["role"] == "admin":
        await callback.answer("Администратор работает через веб-панель RoomFlow.", show_alert=True)
        return

    act = callback_data.action
    if act == "manage":
        text, markup = await _build_key_manage_view(user, callback_data.key_id)
        await _edit_live_menu(callback, user, text, markup)
        await callback.answer()
        return

    if act == "pickup_prompt":
        key_row = await get_key_by_id(callback_data.key_id)
        if not key_row:
            await callback.answer("Ключ не найден.", show_alert=True)
            return
        if key_row["status"] != "available":
            if key_row["current_holder_id"] == user["id"]:
                await callback.answer("Этот ключ уже у вас.", show_alert=True)
                return
            holder = key_row["holder_name"] or "другой преподаватель"
            since = format_short_time(key_row["issued_at"])
            if key_row["status"] == "pending_return":
                await callback.answer(
                    f"🔑 {key_row['name']}\n⏳ {holder} уже сдаёт этот ключ (с {since}).",
                    show_alert=True,
                )
                return
            if key_row["access_level"] == "restricted" and not user["can_access_restricted"]:
                await callback.answer(
                    f"🔒 «{key_row['name']}» — спецключ.\nУ вас нет допуска — попросите администратора.",
                    show_alert=True,
                )
                return
            text, markup = await _build_ask_key_confirm_view(key_row)
            await _edit_live_menu(callback, user, text, markup)
            await callback.answer()
            return

        state = await get_teacher_active_state(user["id"])
        if state["self_picked_count"] >= 1:
            self_key = state["self_picked_key"]
            await callback.answer(
                f"«{key_row['name']}» свободен, но у вас уже есть «{self_key['name']}». Сначала сдайте его.",
                show_alert=True,
            )
            return

        if key_row["access_level"] == "restricted" and not user["can_access_restricted"]:
            await callback.answer(
                f"«{key_row['name']}» — спецключ. Попросите администратора выдать его.",
                show_alert=True,
            )
            return
        text, markup = await _build_pickup_confirm_view(key_row)
        await _edit_live_menu(callback, user, text, markup)
        await callback.answer()
        return

    if act == "ask_send":
        try:
            res = await request_key_from_holder(user["id"], callback_data.key_id)
            await callback.answer(
                f"Запрос отправлен: {_short_name(res['holder_name'])}",
                show_alert=False,
            )
            text, markup = await _build_home_view(
                user,
                notice=f"Попросили «{res['key_name']}» у {_short_name(res['holder_name'])}.",
            )
            await _edit_live_menu(callback, user, text, markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return

    if act in ("pickup", "pickup_confirm"):
        try:
            res = await pickup_key(user["id"], callback_data.key_id)
            await callback.answer(f"Ключ «{res['key_name']}» выдан вам", show_alert=False)
            text, markup = await _build_home_view(user, notice=f"Ключ «{res['key_name']}» теперь на руках.")
            await _edit_live_menu(callback, user, text, markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return

    if act == "transfer_pick":
        text, markup = await _build_transfer_teachers_view(user, callback_data.key_id, page=1)
        await _edit_live_menu(callback, user, text, markup)
        await callback.answer()
        return

    if act == "return_confirm":
        key_row = await get_key_by_id(callback_data.key_id)
        if not key_row or key_row["current_holder_id"] != user["id"]:
            await callback.answer("Этот ключ не закреплён за вами.", show_alert=True)
            return
        text, markup = await _build_return_confirm_view(key_row)
        await _edit_live_menu(callback, user, text, markup)
        await callback.answer()
        return

    if act in ("return_req", "ret_admin", "ret_guard", "ret_keybox"):
        place_map = {
            "return_req": "admin",
            "ret_admin": "admin",
            "ret_guard": "guard",
            "ret_keybox": "keybox",
        }
        place = place_map[act]
        try:
            res = await request_return(user["id"], callback_data.key_id, return_place=place)
            if res.get("instant"):
                await callback.answer(
                    f"Сдан «{res['key_name']}»",
                    show_alert=False,
                )
                notice = f"Сдан «{res['key_name']}» ({res['return_place_label']})."
            else:
                await callback.answer(
                    f"Заявка на возврат «{res['key_name']}» отправлена",
                    show_alert=False,
                )
                notice = f"Заявка на возврат «{res['key_name']}» отправлена."
            text, markup = await _build_home_view(user, notice=notice)
            await _edit_live_menu(callback, user, text, markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return


@router.callback_query(TeacherPageCB.filter())
async def cb_teacher_page(callback: CallbackQuery, callback_data: TeacherPageCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return
    text, markup = await _build_transfer_teachers_view(user, callback_data.key_id, callback_data.page)
    await _edit_live_menu(callback, user, text, markup)
    await callback.answer()


@router.callback_query(TransferTargetCB.filter())
async def cb_transfer_target(callback: CallbackQuery, callback_data: TransferTargetCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    key_row = await get_key_by_id(callback_data.key_id)
    to_user = await get_user_by_id(callback_data.to_user_id)
    if not key_row or key_row["current_holder_id"] != user["id"]:
        await callback.answer("Этот ключ больше не закреплён за вами.", show_alert=True)
        return
    if not to_user or not to_user["is_active"] or to_user["role"] != "teacher":
        await callback.answer("Выбранный преподаватель недоступен.", show_alert=True)
        return
    if key_row["access_level"] == "restricted" and not to_user["can_access_restricted"]:
        await callback.answer(
            f"У коллеги {to_user['full_name']} нет допуска к спецключу «{key_row['name']}».",
            show_alert=True,
        )
        return

    text, markup = await _build_transfer_confirm_view(key_row, to_user)
    await _edit_live_menu(callback, user, text, markup)
    await callback.answer()


@router.callback_query(TransferConfirmCB.filter())
async def cb_transfer_confirm(callback: CallbackQuery, callback_data: TransferConfirmCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] == "admin":
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    try:
        res = await request_transfer(user["id"], callback_data.key_id, callback_data.to_user_id)
        await callback.answer(
            f"Запрос отправлен: {_short_name(res['to_name'])}",
            show_alert=False,
        )
        text, markup = await _build_home_view(
            user,
            notice=f"Передача «{res['key_name']}» отправлена → {_short_name(res['to_name'])}.",
        )
        await _edit_live_menu(callback, user, text, markup)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)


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
            await callback.answer(lbl, show_alert=False)
            text, markup = await _build_home_view(user, notice=lbl + ".")
            await _edit_live_menu(callback, user, text, markup)
        elif decision in ("accept", "decline"):
            accept = decision == "accept"
            res = await respond_transfer(callback_data.tx_id, user["id"], accept=accept)
            if res.get("initiated_by") == "recipient":
                msg = (
                    f"Ключ «{res['key_name']}» передан → {_short_name(res['to_name'])}"
                    if accept
                    else f"Запрос на «{res['key_name']}» отклонён"
                )
            else:
                msg = (
                    f"Ключ «{res['key_name']}» принят"
                    if accept
                    else f"Передача «{res['key_name']}» отклонена"
                )
            await callback.answer(msg, show_alert=False)
            text, markup = await _build_home_view(user, notice=msg)
            await _edit_live_menu(callback, user, text, markup)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)


@router.message(F.text & ~F.text.startswith("/"))
async def msg_any_text_menu(message: Message) -> None:
    if not message.from_user:
        return
    user = await _resolve_user_or_deny(message.from_user.id, message.from_user.username)
    if not user:
        return
    if user["role"] == "admin":
        await message.answer(_admin_web_panel_text(user), parse_mode="HTML")
        return
    await _try_delete_message(message)
    text, markup = await _build_home_view(user)
    await _send_live_menu(message, user, text, markup)


@router.callback_query()
async def cb_fallback_legacy(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if user and user["role"] == "admin":
        await callback.answer("Управление администратора перенесено в веб-панель RoomFlow.", show_alert=True)
        return
    if user and user["role"] == "teacher":
        text, markup = await _build_home_view(user, notice="Меню обновлено")
        await _edit_live_menu(callback, user, text, markup)
        await callback.answer("Меню обновлено", show_alert=False)
        return
    await callback.answer("Ваш аккаунт не привязан.", show_alert=True)
