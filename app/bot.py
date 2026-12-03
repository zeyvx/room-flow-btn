from __future__ import annotations

import html
import logging
import math
from typing import Any

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.filters.callback_data import CallbackData
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.db import format_short_time
from app.services import (
    BusinessError,
    admin_force_return,
    bind_user_by_code,
    cancel_transfer,
    get_key_by_id,
    get_teacher_active_state,
    get_user_by_id,
    get_user_by_telegram,
    list_active_colleagues,
    list_keys_with_holders,
    list_pending_returns,
    pickup_key,
    request_return,
    request_transfer,
    resolve_return,
    respond_transfer,
    send_eod_reminders,
)

logger = logging.getLogger("roomflow.bot")

KEYS_PER_PAGE = 6
TEACHERS_PER_PAGE = 6
ADMIN_KEYS_PER_PAGE = 6


class MenuCB(CallbackData, prefix="menu"):
    action: str


class KeysPageCB(CallbackData, prefix="kpage"):
    mode: str
    flt: str
    page: int


class KeyActionCB(CallbackData, prefix="kact"):
    key_id: int
    action: str


class AdminKeyCB(CallbackData, prefix="admkey"):
    key_id: int
    action: str
    flt: str
    page: int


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


async def _safe_edit(message: Message, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    try:
        await message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc).lower():
            return
        raise


async def _send_fresh_below(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    delete_old: bool = True,
) -> None:
    if delete_old:
        try:
            await message.delete()
        except TelegramBadRequest:
            pass
    await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)


async def _build_admin_home_view(user: dict[str, Any], notice: str | None = None) -> tuple[str, InlineKeyboardMarkup]:
    all_keys = await list_keys_with_holders()
    pending_returns = await list_pending_returns()

    avail_cnt = sum(1 for k in all_keys if k["status"] == "available")
    issued_cnt = sum(1 for k in all_keys if k["status"] == "issued")
    pend_cnt = len(pending_returns)

    lines = [
        "🛡 <b>RoomFlow — Панель администратора</b>",
        "━━━━━━━━━━━━━━━",
        f"👤 <b>{html.escape(user['full_name'])}</b>",
        "",
        f"🟢 Свободно: <b>{avail_cnt}</b> · 🔴 Выдано: <b>{issued_cnt}</b> · ⏳ На возврате: <b>{pend_cnt}</b>",
    ]
    if notice:
        lines.extend(["", f"<i>{html.escape(notice)}</i>"])

    builder = InlineKeyboardBuilder()
    ret_label = f"⏳ Заявки на возврат ({pend_cnt})" if pend_cnt else "⏳ Заявки на возврат"
    builder.row(
        InlineKeyboardButton(
            text="📋 Статус всех ключей",
            callback_data=KeysPageCB(mode="admin_status", flt="all", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=ret_label,
            callback_data=MenuCB(action="admin_returns").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="🔔 Напомнить о возврате",
            callback_data=MenuCB(action="admin_remind").pack(),
        ),
        InlineKeyboardButton(
            text="🔄 Обновить",
            callback_data=MenuCB(action="home").pack(),
        ),
    )
    return "\n".join(lines), builder.as_markup()


async def _build_home_view(user: dict[str, Any], notice: str | None = None) -> tuple[str, InlineKeyboardMarkup]:
    if user["role"] == "admin":
        return await _build_admin_home_view(user, notice=notice)

    state = await get_teacher_active_state(user["id"])
    held_keys = state["held_keys"]
    self_picked_count = state["self_picked_count"]
    incoming = state["incoming_transfers"]

    lines = [
        "🔑 <b>RoomFlow — Учёт ключей</b>",
        "━━━━━━━━━━━━━━━",
        f"👤 <b>{html.escape(user['full_name'])}</b>",
    ]

    if notice:
        lines.extend(["", f"<i>{html.escape(notice)}</i>"])

    builder = InlineKeyboardBuilder()

    if held_keys:
        lines.append("")
        lines.append(f"🏷 <b>Ключи на руках ({len(held_keys)}):</b>")
        for idx, k in enumerate(held_keys, start=1):
            via_label = "взят сам" if k.get("acquired_via", "pickup") == "pickup" else "передан коллегой"
            since = format_short_time(k["issued_at"])
            status_suffix = ""
            if k.get("pending_return"):
                status_suffix = " · <i>⏳ ждёт админа</i>"
            elif k.get("outgoing_transfer"):
                to_short = _short_name(k["outgoing_transfer"]["to_name"])
                status_suffix = f" · <i>⏳ передаётся → {html.escape(to_short)}</i>"
            lines.append(
                f"{idx}. <code>{html.escape(k['name'])}</code> — {via_label}, с <code>{html.escape(since)}</code>{status_suffix}"
            )

        if len(held_keys) == 1:
            k = held_keys[0]
            if k.get("pending_return"):
                builder.row(
                    InlineKeyboardButton(
                        text=f"⏳ {k['name']}: ожидает подтверждения возврата",
                        callback_data=NoopCB(tag="wait_ret").pack(),
                    )
                )
            elif k.get("outgoing_transfer"):
                tx = k["outgoing_transfer"]
                builder.row(
                    InlineKeyboardButton(
                        text=f"❌ Отменить передачу ({k['name']})",
                        callback_data=TransferRespCB(tx_id=tx["id"], decision="cancel").pack(),
                    )
                )
            else:
                builder.row(
                    InlineKeyboardButton(
                        text="🤝 Передать коллеге",
                        callback_data=KeyActionCB(key_id=k["id"], action="transfer_pick").pack(),
                    ),
                    InlineKeyboardButton(
                        text="↩️ Сдать админу",
                        callback_data=KeyActionCB(key_id=k["id"], action="return_confirm").pack(),
                    ),
                )
        else:
            for k in held_keys:
                if k.get("pending_return"):
                    btn_text = f"⏳ {k['name']} (ожидает админа)"
                elif k.get("outgoing_transfer"):
                    btn_text = f"⏳ {k['name']} (передаётся)"
                else:
                    btn_text = f"🔑 {k['name']} · Передать / Сдать"
                builder.row(
                    InlineKeyboardButton(
                        text=btn_text,
                        callback_data=KeyActionCB(key_id=k["id"], action="manage").pack(),
                    )
                )
    else:
        lines.append("")
        lines.append("📦 <b>Ключи на руках:</b> <i>нет</i>")

    if self_picked_count == 0:
        builder.row(
            InlineKeyboardButton(
                text="🔑 Взять ключ",
                callback_data=KeysPageCB(mode="take", flt="free", page=1).pack(),
            )
        )
    else:
        lines.append("")
        lines.append("ℹ️ <i>Свой ключ уже взят (1/1). Новый ключ можно получить только по передаче от коллег.</i>")

    if incoming:
        lines.append("")
        lines.append(f"📥 <b>Входящие передачи ({len(incoming)}):</b>")
        for tx in incoming[:3]:
            lines.append(
                f"• <code>{html.escape(tx['key_name'])}</code> от <b>{html.escape(_short_name(tx['from_name']))}</b>"
            )
        builder.row(
            InlineKeyboardButton(
                text=f"📥 Входящие передачи ({len(incoming)})",
                callback_data=MenuCB(action="incoming").pack(),
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="🔄 Входящие передачи",
                callback_data=MenuCB(action="incoming").pack(),
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔄 Обновить", callback_data=MenuCB(action="home").pack())
    )

    return "\n".join(lines), builder.as_markup()


async def _build_key_manage_view(user: dict[str, Any], key_id: int) -> tuple[str, InlineKeyboardMarkup]:
    state = await get_teacher_active_state(user["id"])
    target_key = next((k for k in state["held_keys"] if k["id"] == key_id), None)
    if not target_key:
        return await _build_home_view(user)

    via_label = "взят самостоятельно" if target_key.get("acquired_via", "pickup") == "pickup" else "получен по передаче"
    since = format_short_time(target_key["issued_at"])

    lines = [
        f"🔑 <b>Управление ключом:</b> <code>{html.escape(target_key['name'])}</code>",
        "━━━━━━━━━━━━━━━",
        f"📌 <b>Способ получения:</b> {via_label}",
        f"⏱ <b>На руках с:</b> <code>{html.escape(since)}</code>",
    ]

    builder = InlineKeyboardBuilder()
    if target_key.get("pending_return"):
        lines.append("⏳ <b>Статус:</b> заявка на возврат отправлена администратору.")
    elif target_key.get("outgoing_transfer"):
        tx = target_key["outgoing_transfer"]
        lines.append(
            f"⏳ <b>Передача:</b> отправлен запрос преподавателю <b>{html.escape(tx['to_name'])}</b>."
        )
        builder.row(
            InlineKeyboardButton(
                text="❌ Отменить передачу",
                callback_data=TransferRespCB(tx_id=tx["id"], decision="cancel").pack(),
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="🤝 Передать коллеге",
                callback_data=KeyActionCB(key_id=key_id, action="transfer_pick").pack(),
            ),
            InlineKeyboardButton(
                text="↩️ Сдать админу",
                callback_data=KeyActionCB(key_id=key_id, action="return_confirm").pack(),
            ),
        )

    builder.row(InlineKeyboardButton(text="◀️ В меню", callback_data=MenuCB(action="home").pack()))
    return "\n".join(lines), builder.as_markup()


async def _build_take_keys_view(page: int, flt: str = "free") -> tuple[str, InlineKeyboardMarkup]:
    raw_keys = await list_keys_with_holders()
    available_count = sum(1 for k in raw_keys if k["status"] == "available")

    if flt == "free":
        keys = sorted([k for k in raw_keys if k["status"] == "available"], key=lambda k: k["name"])
    else:
        keys = sorted(raw_keys, key=lambda k: (0 if k["status"] == "available" else 1, k["name"]))

    total_pages = max(1, math.ceil(len(keys) / KEYS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * KEYS_PER_PAGE
    chunk = keys[start : start + KEYS_PER_PAGE]

    text = (
        "🔑 <b>Взять ключ</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"🟢 Свободных ключей: <b>{available_count}</b> из <b>{len(raw_keys)}</b>\n"
        "<i>Выберите свободный ключ (🟢) или нажмите на занятый (🔴), чтобы узнать, у кого он.</i>"
    )

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'free' else ''}🟢 Свободные ({available_count})",
            callback_data=KeysPageCB(mode="take", flt="free", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'all' else ''}Все ({len(raw_keys)})",
            callback_data=KeysPageCB(mode="take", flt="all", page=1).pack(),
        ),
    )

    if not chunk:
        builder.row(
            InlineKeyboardButton(
                text="Свободных ключей сейчас нет",
                callback_data=NoopCB(tag="empty").pack(),
            )
        )
    else:
        for k in chunk:
            if k["status"] == "available":
                lock = "🔒 " if k["access_level"] == "restricted" else ""
                label = f"🟢 {lock}{k['name']}"
            else:
                label = f"🔴 {k['name']}"
            builder.button(
                text=label,
                callback_data=KeyActionCB(key_id=k["id"], action="pickup_prompt"),
            )
        builder.adjust(2, *([2] * math.ceil(len(chunk) / 2)))

    nav_row: list[InlineKeyboardButton] = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(text="◀️ Назад", callback_data=KeysPageCB(mode="take", flt=flt, page=page - 1).pack())
        )
    nav_row.append(
        InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data=NoopCB(tag="page").pack())
    )
    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=KeysPageCB(mode="take", flt=flt, page=page + 1).pack())
        )
    builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()))
    return text, builder.as_markup()


async def _build_pickup_confirm_view(key_row: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    lock_note = "\n🔒 <i>Ключ со спецдопуском</i>" if key_row["access_level"] == "restricted" else ""
    text = (
        "🔑 <b>Подтверждение взятия ключа</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"<b>Ключ:</b> <code>{html.escape(key_row['name'])}</code>"
        f"{lock_note}\n\n"
        "Подтвердить, что вы берёте этот ключ?"
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"✅ Да, взять {key_row['name']}",
            callback_data=KeyActionCB(key_id=key_row["id"], action="pickup_confirm").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад к списку",
            callback_data=KeysPageCB(mode="take", flt="free", page=1).pack(),
        ),
        InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_return_confirm_view(key_row: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    text = (
        "↩️ <b>Сдача ключа администратору</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"<b>Ключ:</b> <code>{html.escape(key_row['name'])}</code>\n\n"
        "Передайте физический ключ администратору / на вахту и отправьте заявку на подтверждение возврата."
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✅ Отправить заявку на возврат",
            callback_data=KeyActionCB(key_id=key_row["id"], action="return_req").pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="home").pack()),
    )
    return text, builder.as_markup()


async def _build_transfer_teachers_view(user: dict[str, Any], key_id: int, page: int) -> tuple[str, InlineKeyboardMarkup]:
    colleagues = await list_active_colleagues(exclude_user_id=user["id"])
    key_row = await get_key_by_id(key_id)
    key_name = key_row["name"] if key_row else ""

    total_pages = max(1, math.ceil(len(colleagues) / TEACHERS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * TEACHERS_PER_PAGE
    chunk = colleagues[start : start + TEACHERS_PER_PAGE]

    text = (
        f"🤝 <b>Передача ключа:</b> <code>{html.escape(key_name)}</code>\n"
        "━━━━━━━━━━━━━━━\n"
        "Выберите преподавателя, которому передаёте ключ.\n"
        "<i>После выбора вы подтвердите передачу, а коллега подтвердит получение.</i>"
    )

    builder = InlineKeyboardBuilder()
    if not chunk:
        builder.row(
            InlineKeyboardButton(text="Нет доступных преподавателей", callback_data=NoopCB(tag="nocol").pack())
        )
    else:
        for c in chunk:
            cnt = int(c.get("held_keys_count") or 0)
            suffix = f" (ключей: {cnt})" if cnt > 0 else ""
            label = f"👤 {_short_name(c['full_name'])}{suffix}"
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


async def _build_transfer_confirm_view(key_row: dict[str, Any], to_user: dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    text = (
        "🤝 <b>Подтверждение передачи ключа</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"<b>Ключ:</b> <code>{html.escape(key_row['name'])}</code>\n"
        f"<b>Получатель:</b> {html.escape(to_user['full_name'])}\n\n"
        "Передайте физический ключ преподавателю и подтвердите передачу.\n"
        "<i>После вашего подтверждения получатель должен нажать «Подтвердить получение» у себя в боте.</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✅ Подтвердить передачу",
            callback_data=TransferConfirmCB(key_id=key_row["id"], to_user_id=to_user["id"]).pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Выбрать другого",
            callback_data=KeyActionCB(key_id=key_row["id"], action="transfer_pick").pack(),
        ),
        InlineKeyboardButton(text="🏠 В меню", callback_data=MenuCB(action="home").pack()),
    )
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


async def _build_admin_status_view(page: int, flt: str = "all") -> tuple[str, InlineKeyboardMarkup]:
    all_keys = await list_keys_with_holders()
    issued_cnt = sum(1 for k in all_keys if k["status"] == "issued")
    pending_ret_cnt = sum(1 for k in all_keys if k["status"] == "pending_return")
    avail_cnt = sum(1 for k in all_keys if k["status"] == "available")

    if flt == "issued":
        keys = [k for k in all_keys if k["status"] == "issued"]
    elif flt == "pending":
        keys = [k for k in all_keys if k["status"] == "pending_return"]
    elif flt == "free":
        keys = [k for k in all_keys if k["status"] == "available"]
    else:
        keys = all_keys

    total_pages = max(1, math.ceil(len(keys) / ADMIN_KEYS_PER_PAGE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * ADMIN_KEYS_PER_PAGE
    chunk = keys[start : start + ADMIN_KEYS_PER_PAGE]

    lines = [
        "📋 <b>Статус всех ключей (Админ)</b>",
        "━━━━━━━━━━━━━━━",
        f"🟢 Свободно: <b>{avail_cnt}</b> · 🔴 Выдано: <b>{issued_cnt}</b> · 🟡 Возврат: <b>{pending_ret_cnt}</b>",
        "",
    ]

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'all' else ''}Все",
            callback_data=KeysPageCB(mode="admin_status", flt="all", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'issued' else ''}Выданы",
            callback_data=KeysPageCB(mode="admin_status", flt="issued", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'pending' else ''}Возврат",
            callback_data=KeysPageCB(mode="admin_status", flt="pending", page=1).pack(),
        ),
        InlineKeyboardButton(
            text=f"{'• ' if flt == 'free' else ''}Свободны",
            callback_data=KeysPageCB(mode="admin_status", flt="free", page=1).pack(),
        ),
    )

    if not chunk:
        lines.append("<i>По выбранному фильтру ключей нет.</i>")
    else:
        for k in chunk:
            if k["status"] == "available":
                lines.append(f"🟢 <code>{html.escape(k['name'])}</code> — <i>доступно</i>")
            elif k["status"] == "pending_return":
                holder = html.escape(_short_name(k["holder_name"] or "—"))
                lines.append(
                    f"🟡 <code>{html.escape(k['name'])}</code> — <b>{holder}</b> (<i>ожидает возврата</i>)"
                )
                if k.get("pending_return_id"):
                    builder.row(
                        InlineKeyboardButton(
                            text=f"✅ Принять возврат: {k['name']}",
                            callback_data=ReturnAdminCB(ret_id=k["pending_return_id"], decision="confirm").pack(),
                        )
                    )
            else:
                holder = html.escape(_short_name(k["holder_name"] or "—"))
                via = "сам" if k.get("acquired_via", "pickup") == "pickup" else "передача"
                since = html.escape(format_short_time(k["issued_at"]))
                lines.append(f"🔴 <code>{html.escape(k['name'])}</code> — <b>{holder}</b> ({via}, <code>{since}</code>)")
                builder.row(
                    InlineKeyboardButton(
                        text=f"↩️ Вернуть в базу: {k['name']}",
                        callback_data=AdminKeyCB(key_id=k["id"], action="force_return", flt=flt, page=page).pack(),
                    )
                )

    nav_row: list[InlineKeyboardButton] = []
    if page > 1:
        nav_row.append(
            InlineKeyboardButton(
                text="◀️ Назад",
                callback_data=KeysPageCB(mode="admin_status", flt=flt, page=page - 1).pack(),
            )
        )
    nav_row.append(InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data=NoopCB(tag="adm").pack()))
    if page < total_pages:
        nav_row.append(
            InlineKeyboardButton(
                text="Вперёд ▶️",
                callback_data=KeysPageCB(mode="admin_status", flt=flt, page=page + 1).pack(),
            )
        )
    builder.row(*nav_row)
    builder.row(
        InlineKeyboardButton(
            text="🔄 Обновить",
            callback_data=KeysPageCB(mode="admin_status", flt=flt, page=page).pack(),
        ),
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
        self_key = state["self_picked_key"]
        key_name = self_key["name"] if self_key else ""
        await callback.answer(
            f"Вы уже взяли 1 ключ самостоятельно («{key_name}»). Дополнительный ключ вам может только передать коллега.",
            show_alert=True,
        )
        return

    if action == "admin_remind":
        if user["role"] != "admin":
            await callback.answer("Доступно только администратору.", show_alert=True)
            return
        res = await send_eod_reminders(manual=True)
        await callback.answer(
            f"Отправлено напоминаний: {res['sent_dms']} (открытых ключей: {res['unreturned_count']}).",
            show_alert=True,
        )
        text, markup = await _build_admin_home_view(
            user,
            notice=f"Напоминание отправлено (открытых ключей: {res['unreturned_count']}).",
        )
        await _send_fresh_below(callback.message, text, markup)
        return

    if action == "home":
        text, markup = await _build_home_view(user)
    elif action == "incoming":
        if user["role"] == "admin":
            text, markup = await _build_admin_home_view(user)
        else:
            text, markup = await _build_incoming_transfers_view(user)
    elif action == "admin_status":
        if user["role"] != "admin":
            await callback.answer("Раздел «Статус всех ключей» доступен только администратору.", show_alert=True)
            return
        text, markup = await _build_admin_status_view(page=1, flt="all")
    elif action == "admin_returns":
        if user["role"] != "admin":
            await callback.answer("Доступно только администратору.", show_alert=True)
            return
        text, markup = await _build_admin_returns_view()
    else:
        text, markup = await _build_home_view(user)

    await _safe_edit(callback.message, text, reply_markup=markup)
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
        text, markup = await _build_admin_status_view(callback_data.page, callback_data.flt)
    else:
        if user["role"] == "admin":
            await callback.answer("Администратор не берёт ключи как преподаватель.", show_alert=True)
            return
        state = await get_teacher_active_state(user["id"])
        if state["self_picked_count"] >= 1:
            self_key = state["self_picked_key"]
            await callback.answer(
                f"Вы уже взяли 1 ключ самостоятельно («{self_key['name']}»). Второй ключ нельзя взять самому — его может только передать коллега.",
                show_alert=True,
            )
            return
        text, markup = await _build_take_keys_view(callback_data.page, callback_data.flt)

    await _safe_edit(callback.message, text, reply_markup=markup)
    await callback.answer()


@router.callback_query(AdminKeyCB.filter())
async def cb_admin_key_action(callback: CallbackQuery, callback_data: AdminKeyCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user or user["role"] != "admin":
        await callback.answer("Доступно только администратору.", show_alert=True)
        return

    if callback_data.action == "force_return":
        try:
            try:
                await callback.message.delete()
            except TelegramBadRequest:
                pass
            res = await admin_force_return(
                callback_data.key_id,
                admin_label=user["full_name"],
            )
            await callback.answer(f"Ключ «{res['key_name']}» возвращён в статус «доступно».", show_alert=False)
            text, markup = await _build_admin_status_view(callback_data.page, callback_data.flt)
            await _send_fresh_below(callback.message, text, markup, delete_old=False)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)


@router.callback_query(KeyActionCB.filter())
async def cb_key_action(callback: CallbackQuery, callback_data: KeyActionCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    if user["role"] == "admin":
        await callback.answer("Эта операция доступна только преподавателям.", show_alert=True)
        return

    act = callback_data.action
    if act == "manage":
        text, markup = await _build_key_manage_view(user, callback_data.key_id)
        await _safe_edit(callback.message, text, reply_markup=markup)
        await callback.answer()
        return

    if act == "pickup_prompt":
        state = await get_teacher_active_state(user["id"])
        if state["self_picked_count"] >= 1:
            self_key = state["self_picked_key"]
            await callback.answer(
                f"Вы уже взяли 1 ключ самостоятельно («{self_key['name']}»). Второй ключ может только передать коллега.",
                show_alert=True,
            )
            return
        key_row = await get_key_by_id(callback_data.key_id)
        if not key_row:
            await callback.answer("Ключ не найден.", show_alert=True)
            return
        if key_row["status"] != "available":
            holder = key_row["holder_name"] or "другой преподаватель"
            since = format_short_time(key_row["issued_at"])
            await callback.answer(
                f"Ключ «{key_row['name']}» уже занят.\nПолучил(а): {holder}\nВремя: {since}",
                show_alert=True,
            )
            return
        if key_row["access_level"] == "restricted" and not user["can_access_restricted"]:
            await callback.answer(
                f"Нет прав доступа к ключу «{key_row['name']}». Обратитесь к администратору.",
                show_alert=True,
            )
            return
        text, markup = await _build_pickup_confirm_view(key_row)
        await _safe_edit(callback.message, text, reply_markup=markup)
        await callback.answer()
        return

    if act in ("pickup", "pickup_confirm"):
        try:
            res = await pickup_key(user["id"], callback_data.key_id)
            await callback.answer(f"Вы взяли ключ «{res['key_name']}».", show_alert=False)
            text, markup = await _build_home_view(user, notice=f"Вы взяли ключ «{res['key_name']}».")
            await _send_fresh_below(callback.message, text, markup)
        except BusinessError as exc:
            await callback.answer(str(exc), show_alert=True)
        return

    if act == "transfer_pick":
        text, markup = await _build_transfer_teachers_view(user, callback_data.key_id, page=1)
        await _safe_edit(callback.message, text, reply_markup=markup)
        await callback.answer()
        return

    if act == "return_confirm":
        key_row = await get_key_by_id(callback_data.key_id)
        if not key_row or key_row["current_holder_id"] != user["id"]:
            await callback.answer("Этот ключ не закреплён за вами.", show_alert=True)
            return
        text, markup = await _build_return_confirm_view(key_row)
        await _safe_edit(callback.message, text, reply_markup=markup)
        await callback.answer()
        return

    if act == "return_req":
        try:
            res = await request_return(user["id"], callback_data.key_id)
            await callback.answer(
                f"Запрос на возврат ключа «{res['key_name']}» отправлен администратору.",
                show_alert=True,
            )
            text, markup = await _build_home_view(
                user,
                notice=f"Запрос на возврат «{res['key_name']}» отправлен администратору.",
            )
            await _send_fresh_below(callback.message, text, markup)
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
    await _safe_edit(callback.message, text, reply_markup=markup)
    await callback.answer()


@router.callback_query(TransferTargetCB.filter())
async def cb_transfer_target(callback: CallbackQuery, callback_data: TransferTargetCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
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
            f"У преподавателя {to_user['full_name']} нет доступа к спецключу «{key_row['name']}».",
            show_alert=True,
        )
        return

    text, markup = await _build_transfer_confirm_view(key_row, to_user)
    await _safe_edit(callback.message, text, reply_markup=markup)
    await callback.answer()


@router.callback_query(TransferConfirmCB.filter())
async def cb_transfer_confirm(callback: CallbackQuery, callback_data: TransferConfirmCB) -> None:
    if not callback.from_user or not callback.message:
        return
    user = await _resolve_user_or_deny(callback.from_user.id, callback.from_user.username)
    if not user:
        await callback.answer("Доступ запрещён.", show_alert=True)
        return

    try:
        res = await request_transfer(user["id"], callback_data.key_id, callback_data.to_user_id)
        await callback.answer(
            f"Передача подтверждена. Запрос отправлен преподавателю {res['to_name']}.",
            show_alert=True,
        )
        text, markup = await _build_home_view(
            user,
            notice=f"Запрос передачи «{res['key_name']}» отправлен → {_short_name(res['to_name'])}.",
        )
        await _send_fresh_below(callback.message, text, markup)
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
            text, markup = await _build_home_view(user, notice=f"Передача «{res['key_name']}» отменена.")
            await _send_fresh_below(callback.message, text, markup)
        elif decision in ("accept", "decline"):
            accept = decision == "accept"
            res = await respond_transfer(callback_data.tx_id, user["id"], accept=accept)
            msg = (
                f"Вы подтвердили получение ключа «{res['key_name']}»."
                if accept
                else f"Вы отклонили передачу ключа «{res['key_name']}»."
            )
            await callback.answer(msg, show_alert=True)
            if "ВХОДЯЩАЯ ПЕРЕДАЧА КЛЮЧА" in (callback.message.text or ""):
                await _safe_edit(
                    callback.message,
                    (
                        f"{'✅' if accept else '❌'} <b>{'ПЕРЕДАЧА ПРИНЯТА' if accept else 'ПЕРЕДАЧА ОТКЛОНЕНА'}</b>\n"
                        "━━━━━━━━━━━━━━━\n"
                        f"<b>Ключ:</b> <code>{html.escape(res['key_name'])}</code>"
                    ),
                )
                text, markup = await _build_home_view(user, notice=msg)
                await _send_fresh_below(callback.message, text, markup, delete_old=False)
            else:
                text, markup = await _build_home_view(user, notice=msg)
                await _send_fresh_below(callback.message, text, markup)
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
    is_notif_card = "ЗАПРОС НА ВОЗВРАТ КЛЮЧА" in (callback.message.text or "")

    try:
        if not is_notif_card:
            try:
                await callback.message.delete()
            except TelegramBadRequest:
                pass

        res = await resolve_return(
            return_id=callback_data.ret_id,
            confirm=confirm,
            admin_user_id=user["id"],
            admin_label=user["full_name"],
            exclude_chat_id=callback.message.chat.id if is_notif_card else None,
        )
        status_label = "✅ Возврат подтверждён" if confirm else "❌ Возврат отклонён"
        await callback.answer(f"{status_label}: «{res['key_name']}»", show_alert=True)

        if is_notif_card:
            resolved_html = (
                f"{'✅' if confirm else '❌'} <b>{'ВОЗВРАТ ПОДТВЕРЖДЁН' if confirm else 'ВОЗВРАТ ОТКЛОНЁН'}</b>\n"
                "━━━━━━━━━━━━━━━\n"
                f"<b>Ключ:</b> <code>{html.escape(res['key_name'])}</code>\n"
                f"<b>Преподаватель:</b> {html.escape(res['holder_name'])}\n"
                f"<b>Обработал:</b> {html.escape(user['full_name'])}"
            )
            await _safe_edit(callback.message, resolved_html)
            text, markup = await _build_admin_home_view(user)
            await _send_fresh_below(callback.message, text, markup, delete_old=False)
        else:
            pending = await list_pending_returns()
            if pending:
                text, markup = await _build_admin_returns_view()
            else:
                text, markup = await _build_admin_home_view(
                    user,
                    notice=f"{status_label}: «{res['key_name']}».",
                )
            await _send_fresh_below(callback.message, text, markup, delete_old=False)
    except BusinessError as exc:
        await callback.answer(str(exc), show_alert=True)
