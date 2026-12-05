from __future__ import annotations

import html
import logging
import os
from collections.abc import Awaitable, Callable, Iterable
from typing import TYPE_CHECKING, Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from app.db import format_short_time, get_db, now_iso

if TYPE_CHECKING:
    from aiogram import Bot

logger = logging.getLogger("roomflow.notifications")

_bot_instance: Bot | None = None
_teacher_kb_provider: Callable[[int], Awaitable[ReplyKeyboardMarkup | None]] | None = None


def set_bot_instance(bot: Bot | None) -> None:
    global _bot_instance
    _bot_instance = bot


def get_bot_instance() -> Bot | None:
    return _bot_instance


def set_teacher_keyboard_provider(
    provider: Callable[[int], Awaitable[ReplyKeyboardMarkup | None]] | None,
) -> None:
    global _teacher_kb_provider
    _teacher_kb_provider = provider


def _format_user_line(full_name: str, username: str | None) -> str:
    safe_name = html.escape(full_name)
    if username:
        clean_u = username.lstrip("@")
        return f"{safe_name} (<code>@{html.escape(clean_u)}</code>)"
    return safe_name


def _normalize_excludes(
    exclude_chat_id: int | None = None,
    exclude_chat_ids: Iterable[int | None] | None = None,
) -> set[int]:
    excluded: set[int] = set()
    if exclude_chat_id is not None:
        excluded.add(int(exclude_chat_id))
    if exclude_chat_ids is not None:
        for cid in exclude_chat_ids:
            if cid is not None:
                excluded.add(int(cid))
    return excluded


async def _get_admin_chat_targets() -> list[int]:
    targets: set[int] = set()
    env_chat = os.getenv("ADMIN_CHAT_ID", "").strip()
    if env_chat:
        for part in env_chat.split(","):
            part = part.strip()
            if part.lstrip("-").isdigit():
                targets.add(int(part))

    db = await get_db()
    try:
        cur = await db.execute("SELECT value FROM settings WHERE key = 'admin_chat_id'")
        row = await cur.fetchone()
        if row and row["value"]:
            for part in row["value"].split(","):
                part = part.strip()
                if part.lstrip("-").isdigit():
                    targets.add(int(part))

        cur_admins = await db.execute(
            "SELECT telegram_id FROM users WHERE role = 'admin' AND is_active = 1 AND telegram_id IS NOT NULL"
        )
        admin_rows = await cur_admins.fetchall()
        for r in admin_rows:
            if r["telegram_id"] is not None:
                targets.add(int(r["telegram_id"]))
    finally:
        await db.close()

    return sorted(targets)


async def _record_and_send_admin(
    event_type: str,
    title: str,
    html_body: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    exclude_chat_id: int | None = None,
    exclude_chat_ids: Iterable[int | None] | None = None,
) -> None:
    excluded = _normalize_excludes(exclude_chat_id, exclude_chat_ids)
    delivered = 0
    bot = get_bot_instance()
    if bot is not None:
        targets = await _get_admin_chat_targets()
        for chat_id in targets:
            if chat_id in excluded:
                # Teacher/actor in this chat already received a direct message or live menu update
                delivered += 1
                continue
            try:
                await bot.send_message(
                    chat_id=chat_id,
                    text=html_body,
                    parse_mode="HTML",
                    reply_markup=reply_markup,
                )
                delivered += 1
            except Exception as exc:
                logger.warning("Failed to deliver admin notification to %s: %s", chat_id, exc)

    db = await get_db()
    try:
        await db.execute(
            """
            INSERT INTO admin_notifications (event_type, title, html_body, delivered_telegram, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event_type, title, html_body, 1 if delivered > 0 else 0, now_iso()),
        )
        await db.commit()
    finally:
        await db.close()


async def send_teacher_dm(
    telegram_id: int | None,
    text: str,
    reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = None,
    replace_menu: bool = True,
) -> bool:
    if not telegram_id:
        return False
    bot = get_bot_instance()
    if bot is None:
        return False

    markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = reply_markup
    if markup is None and _teacher_kb_provider is not None:
        try:
            markup = await _teacher_kb_provider(int(telegram_id))
        except Exception as exc:
            logger.warning("Failed to build teacher keyboard for %s: %s", telegram_id, exc)
            markup = None

    if markup is None:
        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🏠 В главное меню", callback_data="menu:home")]
            ]
        )

    old_msg_id: int | None = None
    if replace_menu:
        db_read = await get_db()
        try:
            cur = await db_read.execute(
                "SELECT last_menu_msg_id FROM users WHERE telegram_id = ?",
                (telegram_id,),
            )
            row = await cur.fetchone()
            if row and row["last_menu_msg_id"]:
                old_msg_id = int(row["last_menu_msg_id"])
        finally:
            await db_read.close()

    try:
        sent = await bot.send_message(
            chat_id=telegram_id,
            text=text,
            parse_mode="HTML",
            reply_markup=markup,
        )
        if replace_menu:
            if old_msg_id and old_msg_id != sent.message_id:
                try:
                    await bot.delete_message(chat_id=telegram_id, message_id=old_msg_id)
                except Exception:
                    pass
            db_write = await get_db()
            try:
                await db_write.execute(
                    "UPDATE users SET last_menu_msg_id = ? WHERE telegram_id = ?",
                    (sent.message_id, telegram_id),
                )
                await db_write.commit()
            finally:
                await db_write.close()
        return True
    except Exception as exc:
        logger.warning("Failed to DM teacher %s: %s", telegram_id, exc)
        return False


async def notify_admin_pickup(
    key_name: str,
    user_name: str,
    username: str | None,
    ts: str,
    exclude_chat_ids: Iterable[int | None] | None = None,
    self_pickup: bool = True,
) -> None:
    note = (
        "\n\n<i>Ключ взят преподавателем без ожидания; отметку «Подтвердить взятие» можно поставить в панели при необходимости.</i>"
        if self_pickup
        else ""
    )
    text = (
        "🔑 <b>Выдача ключа</b>\n\n"
        f"• <b>Ключ:</b> <code>{html.escape(key_name)}</code>\n"
        f"• <b>Получил(а):</b> {_format_user_line(user_name, username)}\n"
        f"• <b>Время:</b> <code>{html.escape(format_short_time(ts))}</code>"
        f"{note}"
    )
    await _record_and_send_admin(
        "pickup",
        f"Выдача: {key_name}",
        text,
        exclude_chat_ids=exclude_chat_ids,
    )


async def notify_admin_transfer_completed(
    key_name: str,
    from_name: str,
    from_username: str | None,
    to_name: str,
    to_username: str | None,
    ts: str,
    exclude_chat_ids: Iterable[int | None] | None = None,
) -> None:
    text = (
        "🤝 <b>Передача ключа завершена</b>\n\n"
        f"• <b>Ключ:</b> <code>{html.escape(key_name)}</code>\n"
        f"• <b>Передал(а):</b> {_format_user_line(from_name, from_username)}\n"
        f"• <b>Принял(а):</b> {_format_user_line(to_name, to_username)}\n"
        f"• <b>Время:</b> <code>{html.escape(format_short_time(ts))}</code>"
    )
    await _record_and_send_admin(
        "transfer_accept",
        f"Передача: {key_name}",
        text,
        exclude_chat_ids=exclude_chat_ids,
    )


async def notify_admin_return_request(
    return_id: int,
    key_name: str,
    user_name: str,
    username: str | None,
    ts: str,
    exclude_chat_ids: Iterable[int | None] | None = None,
    return_place_label: str = "Передан администратору",
    instant_released: bool = False,
) -> None:
    header = "🗝 <b>Ключ сдан (свободный режим)</b>" if instant_released else "📥 <b>Запрос на возврат ключа</b>"
    hint = (
        "<i>Ключ уже освобождён в системе. Отметьте проверку в веб-панели при необходимости.</i>"
        if instant_released
        else "<i>Проверьте ключ в указанном месте и подтвердите или отклоните возврат в веб-панели.</i>"
    )
    text = (
        f"{header}\n\n"
        f"• <b>Ключ:</b> <code>{html.escape(key_name)}</code>\n"
        f"• <b>Сдал(а):</b> {_format_user_line(user_name, username)}\n"
        f"• <b>Где ключ:</b> {html.escape(return_place_label)}\n"
        f"• <b>Заявка №{return_id}:</b> <code>{html.escape(format_short_time(ts))}</code>\n\n"
        f"{hint}"
    )
    await _record_and_send_admin(
        "return_request",
        f"{'Сдача ключа' if instant_released else 'Запрос возврата'}: {key_name}",
        text,
        exclude_chat_ids=exclude_chat_ids,
    )


async def send_test_admin_notification() -> dict[str, Any]:
    ts = now_iso()
    text = (
        "🔔 <b>Проверка уведомлений RoomFlow</b>\n\n"
        "Веб-панель администратора успешно связана с Telegram-ботом.\n"
        f"• <b>Время:</b> <code>{html.escape(format_short_time(ts))}</code>"
    )
    bot = get_bot_instance()
    targets = await _get_admin_chat_targets()
    delivered = 0
    if bot is not None:
        for chat_id in targets:
            try:
                await bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML")
                delivered += 1
            except Exception as exc:
                logger.warning("Failed test notification to %s: %s", chat_id, exc)

    db = await get_db()
    try:
        await db.execute(
            """
            INSERT INTO admin_notifications (event_type, title, html_body, delivered_telegram, created_at)
            VALUES ('test', 'Тестовое уведомление', ?, ?, ?)
            """,
            (text, 1 if delivered > 0 else 0, ts),
        )
        await db.commit()
    finally:
        await db.close()

    return {
        "bot_running": bot is not None,
        "targets_count": len(targets),
        "delivered_count": delivered,
    }


async def notify_admin_return_resolved(
    key_name: str,
    holder_name: str,
    admin_label: str,
    confirmed: bool,
    ts: str,
    exclude_chat_id: int | None = None,
    exclude_chat_ids: Iterable[int | None] | None = None,
) -> None:
    if confirmed:
        text = (
            "✅ <b>Возврат ключа подтверждён</b>\n\n"
            f"• <b>Ключ:</b> <code>{html.escape(key_name)}</code>\n"
            f"• <b>Сдал(а):</b> {html.escape(holder_name)}\n"
            f"• <b>Подтвердил(а):</b> {html.escape(admin_label)}\n"
            f"• <b>Время:</b> <code>{html.escape(format_short_time(ts))}</code>"
        )
        await _record_and_send_admin(
            "return_confirm",
            f"Возврат подтверждён: {key_name}",
            text,
            exclude_chat_id=exclude_chat_id,
            exclude_chat_ids=exclude_chat_ids,
        )
    else:
        text = (
            "❌ <b>Возврат ключа отклонён</b>\n\n"
            f"• <b>Ключ:</b> <code>{html.escape(key_name)}</code>\n"
            f"• <b>Держатель:</b> {html.escape(holder_name)}\n"
            f"• <b>Решение:</b> {html.escape(admin_label)}\n"
            f"• <b>Время:</b> <code>{html.escape(format_short_time(ts))}</code>"
        )
        await _record_and_send_admin(
            "return_reject",
            f"Возврат отклонён: {key_name}",
            text,
            exclude_chat_id=exclude_chat_id,
            exclude_chat_ids=exclude_chat_ids,
        )


async def notify_admin_eod_summary(
    unreturned_rows: list[dict[str, Any]],
    ts: str,
    exclude_chat_ids: Iterable[int | None] | None = None,
) -> None:
    if not unreturned_rows:
        text = (
            "🌙 <b>Вечерняя сводка по ключам</b>\n\n"
            "Все ключи возвращены и находятся на месте.\n"
            f"• <b>Время проверки:</b> <code>{html.escape(format_short_time(ts))}</code>"
        )
    else:
        lines = [
            "⏰ <b>Вечерняя сводка: невозвращённые ключи</b>",
            "",
        ]
        for idx, item in enumerate(unreturned_rows, start=1):
            status_note = "ждёт подтверждения" if item["status"] == "pending_return" else "на руках"
            lines.append(
                f"{idx}. <code>{html.escape(item['name'])}</code> — "
                f"{html.escape(item['holder_name'])} "
                f"(<i>{status_note}</i>, с <code>{html.escape(format_short_time(item['issued_at']))}</code>)"
            )
        lines.extend(["", f"<b>Всего не сдано:</b> {len(unreturned_rows)}"])
        text = "\n".join(lines)

    await _record_and_send_admin(
        "reminder",
        "Вечерняя сводка по ключам",
        text,
        exclude_chat_ids=exclude_chat_ids,
    )
