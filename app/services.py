from __future__ import annotations

import csv
import html
import io
import re
from datetime import datetime, timedelta
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.db import LOCAL_TZ, format_elapsed_short, format_short_time, generate_bind_code, get_db, now_iso
from app.notifications import (
    notify_admin_eod_summary,
    notify_admin_pickup,
    notify_admin_return_request,
    notify_admin_return_resolved,
    notify_admin_transfer_completed,
    send_teacher_dm,
)
from app.realtime import realtime_manager


class BusinessError(Exception):
    """Domain validation error returned cleanly to bot or HTTP client."""


RETURN_PLACE_LABELS: dict[str, str] = {
    "admin": "Передан администратору",
    "guard": "Оставлен на вахте / у охраны",
    "keybox": "Оставлен в ключнице (никого не было)",
}


def return_place_label(place: str | None) -> str:
    return RETURN_PLACE_LABELS.get((place or "admin").strip(), RETURN_PLACE_LABELS["admin"])


async def get_user_by_telegram(telegram_id: int, username: str | None = None) -> dict[str, Any] | None:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        if row:
            return dict(row)

        if username:
            clean_u = username.lstrip("@").lower()
            cur_u = await db.execute(
                "SELECT * FROM users WHERE LOWER(REPLACE(COALESCE(telegram_username, ''), '@', '')) = ? AND telegram_id IS NULL",
                (clean_u,),
            )
            match = await cur_u.fetchone()
            if match:
                await db.execute(
                    "UPDATE users SET telegram_id = ?, telegram_username = ? WHERE id = ?",
                    (telegram_id, clean_u, match["id"]),
                )
                await db.commit()
                cur_re = await db.execute("SELECT * FROM users WHERE id = ?", (match["id"],))
                reloaded = await cur_re.fetchone()
                if reloaded:
                    res = dict(reloaded)
                    await realtime_manager.broadcast_event(
                        "user_bound",
                        "Привязка Telegram",
                        f"{res['full_name']} (@{clean_u}) вошёл в бота",
                    )
                    return res
                return None
        return None
    finally:
        await db.close()


async def set_user_menu_msg_id(user_id: int, message_id: int | None) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET last_menu_msg_id = ? WHERE id = ?",
            (message_id, user_id),
        )
        await db.commit()
    finally:
        await db.close()


async def bind_user_by_code(telegram_id: int, username: str | None, code: str) -> dict[str, Any]:
    clean_code = code.strip().upper()
    clean_u = username.lstrip("@").lower() if username else None
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_existing = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        existing = await cur_existing.fetchone()
        if existing:
            await db.rollback()
            return dict(existing)

        cur = await db.execute(
            "SELECT * FROM users WHERE UPPER(COALESCE(bind_code, '')) = ? AND is_active = 1",
            (clean_code,),
        )
        target = await cur.fetchone()
        if not target:
            await db.rollback()
            raise BusinessError("Код привязки не найден или учётная запись неактивна.")
        if target["telegram_id"] is not None:
            await db.rollback()
            raise BusinessError("Этот код уже привязан к другому Telegram-аккаунту.")

        await db.execute(
            "UPDATE users SET telegram_id = ?, telegram_username = COALESCE(?, telegram_username) WHERE id = ?",
            (telegram_id, clean_u, target["id"]),
        )
        await db.commit()
        cur_done = await db.execute("SELECT * FROM users WHERE id = ?", (target["id"],))
        done = await cur_done.fetchone()
        res_user = dict(done)
    finally:
        await db.close()

    await realtime_manager.broadcast_event(
        "user_bound",
        "Привязка Telegram",
        f"{res_user['full_name']} подключил(а) Telegram к боту",
    )
    return res_user


async def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_key_by_id(key_id: int) -> dict[str, Any] | None:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT k.*, u.full_name AS holder_name, u.telegram_username AS holder_username, u.telegram_id AS holder_telegram_id
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            WHERE k.id = ?
            """,
            (key_id,),
        )
        row = await cur.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_teacher_active_state(user_id: int) -> dict[str, Any]:
    db = await get_db()
    try:
        cur_keys = await db.execute(
            """
            SELECT * FROM keys
            WHERE current_holder_id = ?
            ORDER BY CASE acquired_via WHEN 'pickup' THEN 0 ELSE 1 END, issued_at ASC, name ASC
            """,
            (user_id,),
        )
        held_keys = [dict(r) for r in await cur_keys.fetchall()]

        for k in held_keys:
            cur_tx = await db.execute(
                """
                SELECT tr.*, u.full_name AS to_name, u.telegram_username AS to_username
                FROM transfer_requests tr
                JOIN users u ON u.id = tr.to_user_id
                WHERE tr.key_id = ? AND tr.from_user_id = ? AND tr.status = 'pending'
                  AND COALESCE(tr.initiated_by, 'sender') = 'sender'
                ORDER BY tr.id DESC LIMIT 1
                """,
                (k["id"], user_id),
            )
            tx_row = await cur_tx.fetchone()
            k["outgoing_transfer"] = dict(tx_row) if tx_row else None

            cur_ask = await db.execute(
                """
                SELECT tr.*, u.full_name AS to_name, u.telegram_username AS to_username
                FROM transfer_requests tr
                JOIN users u ON u.id = tr.to_user_id
                WHERE tr.key_id = ? AND tr.from_user_id = ? AND tr.status = 'pending'
                  AND tr.initiated_by = 'recipient'
                ORDER BY tr.id DESC LIMIT 1
                """,
                (k["id"], user_id),
            )
            ask_row = await cur_ask.fetchone()
            k["incoming_key_request"] = dict(ask_row) if ask_row else None

            cur_ret = await db.execute(
                """
                SELECT * FROM return_requests
                WHERE key_id = ? AND user_id = ? AND status = 'pending'
                ORDER BY id DESC LIMIT 1
                """,
                (k["id"], user_id),
            )
            ret_row = await cur_ret.fetchone()
            k["pending_return"] = dict(ret_row) if ret_row else None

        cur_in = await db.execute(
            """
            SELECT tr.*, k.name AS key_name, k.access_level AS key_access_level,
                   u.full_name AS from_name, u.telegram_username AS from_username
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u ON u.id = tr.from_user_id
            WHERE tr.to_user_id = ? AND tr.status = 'pending'
              AND COALESCE(tr.initiated_by, 'sender') = 'sender'
            ORDER BY tr.id DESC
            """,
            (user_id,),
        )
        incoming = [dict(r) for r in await cur_in.fetchall()]

        cur_out_asks = await db.execute(
            """
            SELECT tr.*, k.name AS key_name, k.access_level AS key_access_level,
                   u.full_name AS from_name, u.telegram_username AS from_username
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u ON u.id = tr.from_user_id
            WHERE tr.to_user_id = ? AND tr.status = 'pending'
              AND tr.initiated_by = 'recipient'
            ORDER BY tr.id DESC
            """,
            (user_id,),
        )
        outgoing_key_requests = [dict(r) for r in await cur_out_asks.fetchall()]

        self_picked_keys = [k for k in held_keys if k.get("acquired_via", "pickup") == "pickup"]
        active_key = held_keys[0] if held_keys else None

        return {
            "held_keys": held_keys,
            "held_count": len(held_keys),
            "self_picked_count": len(self_picked_keys),
            "self_picked_key": self_picked_keys[0] if self_picked_keys else None,
            "active_key": active_key,
            "outgoing_transfer": active_key["outgoing_transfer"] if active_key else None,
            "pending_return": active_key["pending_return"] if active_key else None,
            "incoming_transfers": incoming,
            "outgoing_key_requests": outgoing_key_requests,
        }
    finally:
        await db.close()


async def list_keys_with_holders() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT
                k.*,
                u.full_name AS holder_name,
                u.telegram_id AS holder_telegram_id,
                u.telegram_username AS holder_username,
                u.department AS holder_department,
                (
                    SELECT rr.id FROM return_requests rr
                    WHERE rr.key_id = k.id AND rr.status = 'pending'
                    ORDER BY rr.id DESC LIMIT 1
                ) AS pending_return_id,
                (
                    SELECT tr.id FROM transfer_requests tr
                    WHERE tr.key_id = k.id AND tr.status = 'pending'
                    ORDER BY tr.id DESC LIMIT 1
                ) AS pending_transfer_id,
                (
                    SELECT tr.initiated_by FROM transfer_requests tr
                    WHERE tr.key_id = k.id AND tr.status = 'pending'
                    ORDER BY tr.id DESC LIMIT 1
                ) AS pending_transfer_initiated_by,
                (
                    SELECT tr.to_user_id FROM transfer_requests tr
                    WHERE tr.key_id = k.id AND tr.status = 'pending'
                    ORDER BY tr.id DESC LIMIT 1
                ) AS pending_transfer_to_id,
                (
                    SELECT u2.full_name FROM transfer_requests tr
                    JOIN users u2 ON u2.id = tr.to_user_id
                    WHERE tr.key_id = k.id AND tr.status = 'pending'
                    ORDER BY tr.id DESC LIMIT 1
                ) AS pending_transfer_to_name
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            ORDER BY
                CASE k.status
                    WHEN 'pending_return' THEN 0
                    WHEN 'issued' THEN 1
                    ELSE 2
                END,
                k.name ASC
            """
        )
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def list_pending_transfers() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT tr.*,
                   k.name AS key_name,
                   u_from.full_name AS from_name,
                   u_from.telegram_username AS from_username,
                   u_to.full_name AS to_name,
                   u_to.telegram_username AS to_username,
                   u_to.telegram_id AS to_telegram_id
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u_from ON u_from.id = tr.from_user_id
            JOIN users u_to ON u_to.id = tr.to_user_id
            WHERE tr.status = 'pending'
            ORDER BY tr.id DESC
            """
        )
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def list_active_colleagues(exclude_user_id: int) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT
                u.*,
                COUNT(k.id) AS held_keys_count,
                GROUP_CONCAT(k.name, ', ') AS current_key_name
            FROM users u
            LEFT JOIN keys k ON k.current_holder_id = u.id
            WHERE u.is_active = 1 AND u.role = 'teacher' AND u.id != ?
            GROUP BY u.id
            ORDER BY
                COUNT(k.id) ASC,
                u.full_name ASC
            """,
            (exclude_user_id,),
        )
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def pickup_key(user_id: int, key_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_user = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = await cur_user.fetchone()
        if not user or not user["is_active"]:
            await db.rollback()
            raise BusinessError("Учётная запись неактивна или не найдена.")
        if user["role"] == "admin":
            await db.rollback()
            raise BusinessError("Администратор не берёт ключи как преподаватель.")

        cur_self = await db.execute(
            "SELECT id, name FROM keys WHERE current_holder_id = ? AND acquired_via = 'pickup' LIMIT 1",
            (user_id,),
        )
        already_self_picked = await cur_self.fetchone()
        if already_self_picked:
            await db.rollback()
            raise BusinessError(
                f"Вы уже взяли 1 ключ самостоятельно («{already_self_picked['name']}»). "
                "Второй ключ нельзя взять самому — его может только передать коллега."
            )

        cur_key = await db.execute(
            """
            SELECT k.*, u.full_name AS holder_name
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            WHERE k.id = ?
            """,
            (key_id,),
        )
        key_row = await cur_key.fetchone()
        if not key_row:
            await db.rollback()
            raise BusinessError("Ключ не найден.")

        if key_row["status"] != "available":
            holder = key_row["holder_name"] or "другой преподаватель"
            since = format_short_time(key_row["issued_at"])
            await db.rollback()
            raise BusinessError(f"Ключ «{key_row['name']}» уже занят.\nПолучил(а): {holder}\nВремя: {since}")

        if key_row["access_level"] == "restricted" and not (user["can_access_restricted"] or user["role"] == "admin"):
            await db.rollback()
            raise BusinessError(
                f"Нет допуска к спецключу «{key_row['name']}». Попросите администратора выдать этот ключ."
            )

        await db.execute(
            "UPDATE keys SET status = 'issued', current_holder_id = ?, acquired_via = 'pickup', issued_at = ?, pickup_confirmed = 0, pickup_confirmed_at = NULL WHERE id = ?",
            (user_id, ts, key_id),
        )
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'pickup', ?, ?)
            """,
            (
                key_id,
                key_row["name"],
                user_id,
                f"{user['full_name']} взял(а) ключ «{key_row['name']}»",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await notify_admin_pickup(
        key_name=key_row["name"],
        user_name=user["full_name"],
        username=user["telegram_username"],
        ts=ts,
        exclude_chat_ids=[user["telegram_id"]],
        self_pickup=True,
    )
    await realtime_manager.broadcast_event(
        "pickup",
        f"Выдан ключ «{key_row['name']}»",
        f"{user['full_name']} взял(а) ключ в Telegram",
        key_name=key_row["name"],
    )
    return {"key_name": key_row["name"], "issued_at": ts}


async def request_transfer(from_user_id: int, key_id: int, to_user_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_from = await db.execute("SELECT * FROM users WHERE id = ?", (from_user_id,))
        from_user = await cur_from.fetchone()
        cur_to = await db.execute("SELECT * FROM users WHERE id = ?", (to_user_id,))
        to_user = await cur_to.fetchone()

        if not from_user or not from_user["is_active"]:
            await db.rollback()
            raise BusinessError("Отправитель не найден.")
        if not to_user or not to_user["is_active"]:
            await db.rollback()
            raise BusinessError("Получатель не найден или деактивирован.")
        if to_user["role"] == "admin":
            await db.rollback()
            raise BusinessError("Для сдачи ключа администратору используйте кнопку «Сдать админу».")
        if from_user_id == to_user_id:
            await db.rollback()
            raise BusinessError("Нельзя передать ключ самому себе.")

        cur_key = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        key_row = await cur_key.fetchone()
        if not key_row or key_row["current_holder_id"] != from_user_id:
            await db.rollback()
            raise BusinessError("Этот ключ сейчас не закреплён за вами.")
        if key_row["status"] == "pending_return":
            await db.rollback()
            raise BusinessError("По этому ключу уже отправлена заявка на возврат администратору.")

        if key_row["access_level"] == "restricted" and not (to_user["can_access_restricted"] or to_user["role"] == "admin"):
            await db.rollback()
            raise BusinessError(
                f"У преподавателя {to_user['full_name']} нет допуска к спецключу «{key_row['name']}». "
                "Спецключ можно передать только коллеге с допуском или вернуть администратору."
            )

        cur_pend = await db.execute(
            "SELECT id FROM transfer_requests WHERE key_id = ? AND status = 'pending'",
            (key_id,),
        )
        if await cur_pend.fetchone():
            await db.rollback()
            raise BusinessError("По этому ключу уже есть активный запрос на передачу. Сначала отмените его.")

        cur_ins = await db.execute(
            """
            INSERT INTO transfer_requests (key_id, from_user_id, to_user_id, sender_confirmed, status, created_at)
            VALUES (?, ?, ?, 1, 'pending', ?)
            """,
            (key_id, from_user_id, to_user_id, ts),
        )
        tx_id = cur_ins.lastrowid
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, ?, 'transfer_request', ?, ?)
            """,
            (
                key_id,
                key_row["name"],
                from_user_id,
                to_user_id,
                f"{from_user['full_name']} подтвердил(а) передачу ключа «{key_row['name']}» → {to_user['full_name']}",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    # Notify recipient B in Telegram with inline Confirm / Decline buttons
    lock_tag = " 🔒" if key_row["access_level"] == "restricted" else ""
    dm_text = (
        f"🤝 <b>Передача ключа {html.escape(key_row['name'])}</b>{lock_tag}\n"
        f"От: <b>{html.escape(from_user['full_name'])}</b> · <code>{html.escape(format_short_time(ts))}</code>"
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Принять", callback_data=f"txresp:{tx_id}:accept"),
                InlineKeyboardButton(text="❌ Откл.", callback_data=f"txresp:{tx_id}:decline"),
            ],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
        ]
    )
    dm_sent = await send_teacher_dm(to_user["telegram_id"], dm_text, reply_markup=markup)
    await realtime_manager.broadcast_event(
        "transfer_request",
        f"Передача ключа «{key_row['name']}»",
        f"{from_user['full_name']} → {to_user['full_name']} (ожидает подтверждения в боте)",
        key_name=key_row["name"],
    )

    return {
        "transfer_id": tx_id,
        "key_name": key_row["name"],
        "to_name": to_user["full_name"],
        "dm_sent": dm_sent,
    }


async def request_key_from_holder(requester_user_id: int, key_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_req = await db.execute("SELECT * FROM users WHERE id = ?", (requester_user_id,))
        requester = await cur_req.fetchone()
        if not requester or not requester["is_active"] or requester["role"] != "teacher":
            await db.rollback()
            raise BusinessError("Учётная запись неактивна или не найдена.")

        cur_key = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        key_row = await cur_key.fetchone()
        if not key_row:
            await db.rollback()
            raise BusinessError("Ключ не найден.")
        if key_row["status"] == "available" or key_row["current_holder_id"] is None:
            await db.rollback()
            raise BusinessError(f"Ключ «{key_row['name']}» уже свободен — можно взять напрямую.")
        if key_row["status"] == "pending_return":
            await db.rollback()
            raise BusinessError(f"Ключ «{key_row['name']}» уже сдаётся администратору.")
        if key_row["current_holder_id"] == requester_user_id:
            await db.rollback()
            raise BusinessError("Этот ключ уже у вас.")
        if key_row["access_level"] == "restricted" and not (
            requester["can_access_restricted"] or requester["role"] == "admin"
        ):
            await db.rollback()
            raise BusinessError(
                f"Нет допуска к спецключу «{key_row['name']}». Попросите администратора выдать его."
            )

        holder_id = key_row["current_holder_id"]
        cur_holder = await db.execute("SELECT * FROM users WHERE id = ?", (holder_id,))
        holder = await cur_holder.fetchone()
        if not holder or not holder["is_active"]:
            await db.rollback()
            raise BusinessError("Текущий держатель ключа неактивен.")
        if not holder["telegram_id"]:
            await db.rollback()
            raise BusinessError(
                f"У коллеги {holder['full_name']} не подключён Telegram — нельзя отправить запрос."
            )

        cur_pend = await db.execute(
            "SELECT id, to_user_id, initiated_by FROM transfer_requests WHERE key_id = ? AND status = 'pending'",
            (key_id,),
        )
        pend = await cur_pend.fetchone()
        if pend:
            await db.rollback()
            if pend["to_user_id"] == requester_user_id and pend["initiated_by"] == "recipient":
                raise BusinessError(f"Вы уже попросили «{key_row['name']}» — ждём ответа коллеги.")
            raise BusinessError("По этому ключу уже есть активный запрос на передачу.")

        cur_ins = await db.execute(
            """
            INSERT INTO transfer_requests (key_id, from_user_id, to_user_id, sender_confirmed, initiated_by, status, created_at)
            VALUES (?, ?, ?, 0, 'recipient', 'pending', ?)
            """,
            (key_id, holder_id, requester_user_id, ts),
        )
        tx_id = cur_ins.lastrowid
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, ?, 'transfer_request', ?, ?)
            """,
            (
                key_id,
                key_row["name"],
                requester_user_id,
                holder_id,
                f"{requester['full_name']} попросил(а) ключ «{key_row['name']}» у {holder['full_name']}",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    lock_tag = " 🔒" if key_row["access_level"] == "restricted" else ""
    dm_text = (
        f"🙋 <b>Просят ключ {html.escape(key_row['name'])}</b>{lock_tag}\n"
        f"Коллега: <b>{html.escape(requester['full_name'])}</b> · <code>{html.escape(format_short_time(ts))}</code>"
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Передать", callback_data=f"txresp:{tx_id}:accept"),
                InlineKeyboardButton(text="❌ Отказать", callback_data=f"txresp:{tx_id}:decline"),
            ],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
        ]
    )
    dm_sent = await send_teacher_dm(holder["telegram_id"], dm_text, reply_markup=markup)
    await realtime_manager.broadcast_event(
        "transfer_request",
        f"Запрос ключа «{key_row['name']}»",
        f"{requester['full_name']} просит ключ у {holder['full_name']}",
        key_name=key_row["name"],
    )
    return {
        "transfer_id": tx_id,
        "key_name": key_row["name"],
        "holder_name": holder["full_name"],
        "dm_sent": dm_sent,
    }


async def respond_transfer(tx_id: int, actor_user_id: int, accept: bool) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_tx = await db.execute(
            """
            SELECT tr.*, k.name AS key_name, k.access_level AS key_access_level, k.current_holder_id, k.status AS key_status,
                   u_from.full_name AS from_name, u_from.telegram_username AS from_username, u_from.telegram_id AS from_tg_id,
                   u_to.full_name AS to_name, u_to.telegram_username AS to_username, u_to.telegram_id AS to_tg_id,
                   u_to.can_access_restricted AS to_can_restricted, u_to.role AS to_role
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u_from ON u_from.id = tr.from_user_id
            JOIN users u_to ON u_to.id = tr.to_user_id
            WHERE tr.id = ?
            """,
            (tx_id,),
        )
        tx = await cur_tx.fetchone()
        if not tx:
            await db.rollback()
            raise BusinessError("Запрос на передачу не найден.")
        if tx["status"] != "pending":
            await db.rollback()
            raise BusinessError("Этот запрос на передачу уже обработан.")

        initiated_by = (tx["initiated_by"] if "initiated_by" in tx.keys() else None) or "sender"
        expected_actor_id = tx["from_user_id"] if initiated_by == "recipient" else tx["to_user_id"]
        if expected_actor_id != actor_user_id:
            await db.rollback()
            if initiated_by == "recipient":
                raise BusinessError("Подтвердить или отклонить запрос может только текущий держатель ключа.")
            raise BusinessError("Подтвердить или отклонить передачу может только получатель.")

        if accept:
            if tx["key_access_level"] == "restricted" and not (tx["to_can_restricted"] or tx["to_role"] == "admin"):
                await db.rollback()
                if initiated_by == "recipient":
                    raise BusinessError(
                        f"У коллеги {tx['to_name']} нет допуска к спецключу «{tx['key_name']}»."
                    )
                raise BusinessError(
                    f"У вас нет допуска к спецключу «{tx['key_name']}». Передачу нельзя принять."
                )
            if tx["current_holder_id"] != tx["from_user_id"] or tx["key_status"] != "issued":
                await db.rollback()
                raise BusinessError("Ключ больше не находится у держателя.")

            await db.execute(
                "UPDATE keys SET current_holder_id = ?, acquired_via = 'transfer', issued_at = ?, pickup_confirmed = 1, pickup_confirmed_at = NULL WHERE id = ?",
                (tx["to_user_id"], ts, tx["key_id"]),
            )
            await db.execute(
                "UPDATE transfer_requests SET sender_confirmed = 1, status = 'accepted', resolved_at = ? WHERE id = ?",
                (ts, tx_id),
            )
            accept_details = (
                f"{tx['to_name']} получил(а) ключ «{tx['key_name']}» от {tx['from_name']} (по запросу)"
                if initiated_by == "recipient"
                else f"{tx['to_name']} подтвердил(а) получение ключа «{tx['key_name']}» от {tx['from_name']}"
            )
            await db.execute(
                """
                INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
                VALUES (?, ?, ?, ?, 'transfer_accept', ?, ?)
                """,
                (
                    tx["key_id"],
                    tx["key_name"],
                    tx["to_user_id"],
                    tx["from_user_id"],
                    accept_details,
                    ts,
                ),
            )
        else:
            await db.execute(
                "UPDATE transfer_requests SET status = 'declined', resolved_at = ? WHERE id = ?",
                (ts, tx_id),
            )
            decline_details = (
                f"{tx['from_name']} отклонил(а) запрос ключа «{tx['key_name']}» от {tx['to_name']}"
                if initiated_by == "recipient"
                else f"{tx['to_name']} отклонил(а) передачу ключа «{tx['key_name']}»"
            )
            await db.execute(
                """
                INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
                VALUES (?, ?, ?, ?, 'transfer_decline', ?, ?)
                """,
                (
                    tx["key_id"],
                    tx["key_name"],
                    actor_user_id,
                    tx["to_user_id"] if initiated_by == "recipient" else tx["from_user_id"],
                    decline_details,
                    ts,
                ),
            )
        await db.commit()
    finally:
        await db.close()

    if accept:
        if initiated_by == "recipient":
            await send_teacher_dm(
                tx["to_tg_id"],
                (
                    "✅ <b>Ключ передан вам</b>\n"
                    f"<code>{html.escape(tx['key_name'])}</code> · от <b>{html.escape(tx['from_name'])}</b>"
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="🤝 Передать",
                                callback_data=f"kact:{tx['key_id']}:transfer_pick",
                            ),
                            InlineKeyboardButton(
                                text="↩️ Сдать",
                                callback_data=f"kact:{tx['key_id']}:return_confirm",
                            ),
                        ],
                        [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
                    ]
                ),
            )
        else:
            await send_teacher_dm(
                tx["from_tg_id"],
                (
                    "✅ <b>Передача завершена</b>\n"
                    f"<code>{html.escape(tx['key_name'])}</code> → <b>{html.escape(tx['to_name'])}</b>"
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(text="🔑 Взять ключ", callback_data="kpage:take:free:1"),
                            InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
                        ]
                    ]
                ),
            )
        await notify_admin_transfer_completed(
            key_name=tx["key_name"],
            from_name=tx["from_name"],
            from_username=tx["from_username"],
            to_name=tx["to_name"],
            to_username=tx["to_username"],
            ts=ts,
            exclude_chat_ids=[tx["from_tg_id"], tx["to_tg_id"]],
        )
    else:
        if initiated_by == "recipient":
            await send_teacher_dm(
                tx["to_tg_id"],
                (
                    "❌ <b>Запрос отклонён</b>\n"
                    f"<b>{html.escape(tx['from_name'])}</b> оставил(а) <code>{html.escape(tx['key_name'])}</code> у себя."
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(text="📋 Где ключи?", callback_data="kpage:browse:busy:1"),
                            InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
                        ]
                    ]
                ),
            )
        else:
            await send_teacher_dm(
                tx["from_tg_id"],
                (
                    "❌ <b>Передача отклонена</b>\n"
                    f"<code>{html.escape(tx['key_name'])}</code> остаётся у вас ({html.escape(tx['to_name'])})."
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="🤝 Передать",
                                callback_data=f"kact:{tx['key_id']}:transfer_pick",
                            ),
                            InlineKeyboardButton(
                                text="↩️ Сдать",
                                callback_data=f"kact:{tx['key_id']}:return_confirm",
                            ),
                        ],
                        [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
                    ]
                ),
            )

    await realtime_manager.broadcast_event(
        "transfer_accept" if accept else "transfer_decline",
        f"{'Передача завершена' if accept else 'Запрос отклонён'}: «{tx['key_name']}»"
        if initiated_by == "recipient"
        else f"{'Передача завершена' if accept else 'Передача отклонена'}: «{tx['key_name']}»",
        (
            f"{tx['from_name']} {'передал(а) по запросу →' if accept else 'отклонил(а) запрос от'} {tx['to_name']}"
            if initiated_by == "recipient"
            else f"{tx['to_name']} {'принял(а)' if accept else 'отклонил(а)'} ключ от {tx['from_name']}"
        ),
        key_name=tx["key_name"],
    )
    return {
        "accepted": accept,
        "key_name": tx["key_name"],
        "initiated_by": initiated_by,
        "from_name": tx["from_name"],
        "to_name": tx["to_name"],
    }


async def cancel_transfer(tx_id: int, actor_user_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_tx = await db.execute(
            """
            SELECT tr.*, k.name AS key_name,
                   u_to.telegram_id AS to_tg_id, u_to.full_name AS to_name,
                   u_from.telegram_id AS from_tg_id, u_from.full_name AS from_name
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u_to ON u_to.id = tr.to_user_id
            JOIN users u_from ON u_from.id = tr.from_user_id
            WHERE tr.id = ?
            """,
            (tx_id,),
        )
        tx = await cur_tx.fetchone()
        if not tx or tx["status"] != "pending":
            await db.rollback()
            raise BusinessError("Активный запрос на передачу не найден.")

        initiated_by = (tx["initiated_by"] if "initiated_by" in tx.keys() else None) or "sender"
        expected_actor = tx["to_user_id"] if initiated_by == "recipient" else tx["from_user_id"]
        if expected_actor != actor_user_id:
            await db.rollback()
            raise BusinessError("Отменить запрос может только его инициатор.")

        await db.execute(
            "UPDATE transfer_requests SET status = 'cancelled', resolved_at = ? WHERE id = ?",
            (ts, tx_id),
        )
        cancel_details = (
            f"{tx['to_name']} отменил(а) запрос на ключ «{tx['key_name']}»"
            if initiated_by == "recipient"
            else f"{tx['from_name']} отменил(а) передачу ключа «{tx['key_name']}»"
        )
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, ?, 'transfer_cancel', ?, ?)
            """,
            (
                tx["key_id"],
                tx["key_name"],
                actor_user_id,
                tx["from_user_id"] if initiated_by == "recipient" else tx["to_user_id"],
                cancel_details,
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    if initiated_by == "recipient":
        await send_teacher_dm(
            tx["from_tg_id"],
            (
                "ℹ️ <b>Запрос отменён</b>\n"
                f"<code>{html.escape(tx['key_name'])}</code> — {html.escape(tx['to_name'])}"
            ),
        )
    else:
        await send_teacher_dm(
            tx["to_tg_id"],
            (
                "ℹ️ <b>Передача отменена</b>\n"
                f"<code>{html.escape(tx['key_name'])}</code> — {html.escape(tx['from_name'])}"
            ),
        )
    await realtime_manager.broadcast_event(
        "transfer_cancel",
        f"{'Запрос отменён' if initiated_by == 'recipient' else 'Передача отменена'}: «{tx['key_name']}»",
        f"{tx['to_name'] if initiated_by == 'recipient' else tx['from_name']} отменил(а) запрос",
        key_name=tx["key_name"],
    )
    return {"key_name": tx["key_name"], "initiated_by": initiated_by}


async def admin_cancel_transfer(tx_id: int, admin_label: str = "Администратор (веб-панель)") -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_tx = await db.execute(
            """
            SELECT tr.*, k.name AS key_name,
                   u_from.full_name AS from_name, u_from.telegram_id AS from_tg_id,
                   u_to.full_name AS to_name, u_to.telegram_id AS to_tg_id
            FROM transfer_requests tr
            JOIN keys k ON k.id = tr.key_id
            JOIN users u_from ON u_from.id = tr.from_user_id
            JOIN users u_to ON u_to.id = tr.to_user_id
            WHERE tr.id = ?
            """,
            (tx_id,),
        )
        tx = await cur_tx.fetchone()
        if not tx or tx["status"] != "pending":
            await db.rollback()
            raise BusinessError("Активный запрос на передачу не найден.")

        await db.execute(
            "UPDATE transfer_requests SET status = 'cancelled', resolved_at = ? WHERE id = ?",
            (ts, tx_id),
        )
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'transfer_cancel', ?, ?)
            """,
            (
                tx["key_id"],
                tx["key_name"],
                tx["from_user_id"],
                f"{admin_label} отменил(а) передачу ключа «{tx['key_name']}» ({tx['from_name']} → {tx['to_name']})",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await send_teacher_dm(
        tx["from_tg_id"],
        (
            "ℹ️ <b>Передача снята админом</b>\n"
            f"<code>{html.escape(tx['key_name'])}</code> (→ {html.escape(tx['to_name'])})"
        ),
    )
    await send_teacher_dm(
        tx["to_tg_id"],
        (
            "ℹ️ <b>Передача снята админом</b>\n"
            f"<code>{html.escape(tx['key_name'])}</code>"
        ),
    )
    await realtime_manager.broadcast_event(
        "transfer_cancel",
        f"Передача снята админом: «{tx['key_name']}»",
        f"{tx['from_name']} → {tx['to_name']}",
        key_name=tx["key_name"],
    )
    return {"key_name": tx["key_name"]}


async def request_return(user_id: int, key_id: int, return_place: str = "admin") -> dict[str, Any]:
    clean_place = return_place if return_place in RETURN_PLACE_LABELS else "admin"
    place_txt = return_place_label(clean_place)
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_user = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = await cur_user.fetchone()
        cur_key = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        key_row = await cur_key.fetchone()

        if not user or not key_row or key_row["current_holder_id"] != user_id:
            await db.rollback()
            raise BusinessError("Этот ключ сейчас не числится за вами.")
        if key_row["status"] == "pending_return":
            await db.rollback()
            raise BusinessError("Заявка на возврат этого ключа уже ожидает подтверждения администратора.")

        cur_cfg = await db.execute("SELECT value FROM settings WHERE key = 'require_return_confirm'")
        cfg_row = await cur_cfg.fetchone()
        require_confirm = (cfg_row["value"] if cfg_row else "1") != "0"

        # Cancel any stale pending transfer for this key
        await db.execute(
            "UPDATE transfer_requests SET status = 'cancelled', resolved_at = ? WHERE key_id = ? AND status = 'pending'",
            (ts, key_id),
        )

        if require_confirm:
            await db.execute("UPDATE keys SET status = 'pending_return' WHERE id = ?", (key_id,))
            cur_ret = await db.execute(
                """
                INSERT INTO return_requests (key_id, user_id, return_place, status, verified_by_admin, created_at)
                VALUES (?, ?, ?, 'pending', 0, ?)
                """,
                (key_id, user_id, clean_place, ts),
            )
            ret_id = cur_ret.lastrowid
            await db.execute(
                """
                INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, action, details, created_at)
                VALUES (?, ?, ?, 'return_request', ?, ?)
                """,
                (
                    key_id,
                    key_row["name"],
                    user_id,
                    f"{user['full_name']} запросил(а) возврат ключа «{key_row['name']}» ({place_txt})",
                    ts,
                ),
            )
        else:
            await db.execute(
                "UPDATE keys SET status = 'available', current_holder_id = NULL, acquired_via = 'pickup', issued_at = NULL, pickup_confirmed = 1, pickup_confirmed_at = NULL WHERE id = ?",
                (key_id,),
            )
            cur_ret = await db.execute(
                """
                INSERT INTO return_requests (key_id, user_id, return_place, status, verified_by_admin, created_at, resolved_at)
                VALUES (?, ?, ?, 'confirmed', 0, ?, ?)
                """,
                (key_id, user_id, clean_place, ts, ts),
            )
            ret_id = cur_ret.lastrowid
            await db.execute(
                """
                INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, action, details, created_at)
                VALUES (?, ?, ?, 'return_self', ?, ?)
                """,
                (
                    key_id,
                    key_row["name"],
                    user_id,
                    f"{user['full_name']} сдал(а) ключ «{key_row['name']}» ({place_txt})",
                    ts,
                ),
            )
        await db.commit()
    finally:
        await db.close()

    await notify_admin_return_request(
        return_id=ret_id,
        key_name=key_row["name"],
        user_name=user["full_name"],
        username=user["telegram_username"],
        ts=ts,
        exclude_chat_ids=[user["telegram_id"]],
        return_place_label=place_txt,
        instant_released=not require_confirm,
    )
    if require_confirm:
        await realtime_manager.broadcast_event(
            "return_request",
            f"Заявка на возврат: «{key_row['name']}»",
            f"{user['full_name']} — {place_txt}",
            key_name=key_row["name"],
        )
    else:
        await realtime_manager.broadcast_event(
            "return_self",
            f"Ключ сдан: «{key_row['name']}»",
            f"{user['full_name']} — {place_txt}",
            key_name=key_row["name"],
        )
    return {
        "return_id": ret_id,
        "key_name": key_row["name"],
        "instant": not require_confirm,
        "return_place": clean_place,
        "return_place_label": place_txt,
    }


async def resolve_return(
    return_id: int,
    confirm: bool,
    admin_user_id: int | None = None,
    admin_label: str = "Администратор (веб-панель)",
    exclude_chat_id: int | None = None,
) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_rr = await db.execute(
            """
            SELECT rr.*, k.name AS key_name, u.full_name AS holder_name, u.telegram_id AS holder_tg_id
            FROM return_requests rr
            JOIN keys k ON k.id = rr.key_id
            JOIN users u ON u.id = rr.user_id
            WHERE rr.id = ?
            """,
            (return_id,),
        )
        rr = await cur_rr.fetchone()
        if not rr:
            await db.rollback()
            raise BusinessError("Заявка на возврат не найдена.")
        if rr["status"] != "pending":
            await db.rollback()
            raise BusinessError("Эта заявка на возврат уже обработана.")

        if confirm:
            await db.execute(
                "UPDATE return_requests SET status = 'confirmed', verified_by_admin = 1, admin_user_id = ?, resolved_at = ? WHERE id = ?",
                (admin_user_id, ts, return_id),
            )
            await db.execute(
                "UPDATE keys SET status = 'available', current_holder_id = NULL, acquired_via = 'pickup', issued_at = NULL, pickup_confirmed = 1, pickup_confirmed_at = NULL WHERE id = ?",
                (rr["key_id"],),
            )
            action = "return_confirm"
            details = f"{admin_label} подтвердил(а) возврат ключа «{rr['key_name']}» от {rr['holder_name']}"
        else:
            await db.execute(
                "UPDATE return_requests SET status = 'rejected', admin_user_id = ?, resolved_at = ? WHERE id = ?",
                (admin_user_id, ts, return_id),
            )
            await db.execute(
                "UPDATE keys SET status = 'issued' WHERE id = ? AND current_holder_id = ?",
                (rr["key_id"], rr["user_id"]),
            )
            action = "return_reject"
            details = f"{admin_label} отклонил(а) возврат ключа «{rr['key_name']}»"

        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (rr["key_id"], rr["key_name"], admin_user_id, rr["user_id"], action, details, ts),
        )
        await db.commit()
    finally:
        await db.close()

    if confirm:
        confirm_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="🔑 Взять ключ", callback_data="kpage:take:free:1"),
                    InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
                ]
            ]
        )
        await send_teacher_dm(
            rr["holder_tg_id"],
            (
                "✅ <b>Возврат подтверждён</b>\n"
                f"<code>{html.escape(rr['key_name'])}</code> · <code>{html.escape(format_short_time(ts))}</code>"
            ),
            reply_markup=confirm_markup,
        )
    else:
        reject_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="↩️ Сдать снова",
                        callback_data=f"kact:{rr['key_id']}:return_confirm",
                    ),
                    InlineKeyboardButton(
                        text="🤝 Передать",
                        callback_data=f"kact:{rr['key_id']}:transfer_pick",
                    ),
                ],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
            ]
        )
        await send_teacher_dm(
            rr["holder_tg_id"],
            (
                "❌ <b>Возврат отклонён</b>\n"
                f"<code>{html.escape(rr['key_name'])}</code> остаётся за вами. Сдайте ключ и повторите."
            ),
            reply_markup=reject_markup,
        )

    await notify_admin_return_resolved(
        key_name=rr["key_name"],
        holder_name=rr["holder_name"],
        admin_label=admin_label,
        confirmed=confirm,
        ts=ts,
        exclude_chat_ids=[exclude_chat_id, rr["holder_tg_id"]],
    )
    await realtime_manager.broadcast_event(
        "return_confirm" if confirm else "return_reject",
        f"{'Возврат подтверждён' if confirm else 'Возврат отклонён'}: «{rr['key_name']}»",
        f"Преподаватель: {rr['holder_name']}",
        key_name=rr["key_name"],
    )
    return {"confirmed": confirm, "key_name": rr["key_name"], "holder_name": rr["holder_name"]}


async def admin_force_return(
    key_id: int,
    admin_label: str = "Администратор (веб-панель)",
    exclude_chat_id: int | None = None,
) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_k = await db.execute(
            """
            SELECT k.*, u.full_name AS holder_name, u.telegram_id AS holder_tg_id
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            WHERE k.id = ?
            """,
            (key_id,),
        )
        k = await cur_k.fetchone()
        if not k:
            await db.rollback()
            raise BusinessError("Ключ не найден.")
        if k["status"] == "available":
            await db.rollback()
            raise BusinessError("Ключ уже свободен.")

        await db.execute(
            "UPDATE return_requests SET status = 'confirmed', verified_by_admin = 1, resolved_at = ? WHERE key_id = ? AND status = 'pending'",
            (ts, key_id),
        )
        await db.execute(
            "UPDATE transfer_requests SET status = 'cancelled', resolved_at = ? WHERE key_id = ? AND status = 'pending'",
            (ts, key_id),
        )
        await db.execute(
            "UPDATE keys SET status = 'available', current_holder_id = NULL, acquired_via = 'pickup', issued_at = NULL, pickup_confirmed = 1, pickup_confirmed_at = NULL WHERE id = ?",
            (key_id,),
        )
        holder_name = k["holder_name"] or "—"
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'admin_force_return', ?, ?)
            """,
            (key_id, k["name"], k["current_holder_id"], f"{admin_label} закрыл(а) выдачу ключа «{k['name']}» ({holder_name})", ts),
        )
        await db.commit()
    finally:
        await db.close()

    if k["holder_tg_id"]:
        force_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="🔑 Взять ключ", callback_data="kpage:take:free:1"),
                    InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
                ]
            ]
        )
        await send_teacher_dm(
            k["holder_tg_id"],
            (
                "✅ <b>Ключ закрыт админом</b>\n"
                f"<code>{html.escape(k['name'])}</code> снова свободен."
            ),
            reply_markup=force_markup,
        )
    await notify_admin_return_resolved(
        key_name=k["name"],
        holder_name=holder_name,
        admin_label=admin_label,
        confirmed=True,
        ts=ts,
        exclude_chat_ids=[exclude_chat_id, k["holder_tg_id"]],
    )
    await realtime_manager.broadcast_event(
        "admin_force_return",
        f"Возврат закрыт админом: «{k['name']}»",
        f"Преподаватель: {holder_name}",
        key_name=k["name"],
    )
    return {"key_name": k["name"]}


async def admin_confirm_pickup(
    key_id: int,
    admin_label: str = "Администратор (веб-панель)",
) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_k = await db.execute(
            """
            SELECT k.*, u.full_name AS holder_name
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            WHERE k.id = ?
            """,
            (key_id,),
        )
        k = await cur_k.fetchone()
        if not k:
            await db.rollback()
            raise BusinessError("Ключ не найден.")
        if k["status"] not in ("issued", "pending_return"):
            await db.rollback()
            raise BusinessError("Ключ сейчас свободен — подтверждать взятие не нужно.")

        await db.execute(
            "UPDATE keys SET pickup_confirmed = 1, pickup_confirmed_at = ? WHERE id = ?",
            (ts, key_id),
        )
        holder_name = k["holder_name"] or "Преподаватель"
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'pickup_confirm', ?, ?)
            """,
            (
                key_id,
                k["name"],
                k["current_holder_id"],
                f"{admin_label} отметил(а) взятие ключа «{k['name']}» ({holder_name})",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await realtime_manager.broadcast_event(
        "pickup_confirm",
        f"Взятие отмечено: «{k['name']}»",
        f"Держатель: {holder_name}",
        key_name=k["name"],
    )
    return {"key_name": k["name"], "holder_name": holder_name}


async def admin_issue_key(
    key_id: int,
    user_id: int,
    admin_label: str = "Администратор (веб-панель)",
) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_k = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        k = await cur_k.fetchone()
        if not k:
            await db.rollback()
            raise BusinessError("Ключ не найден.")
        if k["status"] != "available":
            await db.rollback()
            raise BusinessError(f"Ключ «{k['name']}» сейчас не свободен.")

        cur_u = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        u = await cur_u.fetchone()
        if not u or not u["is_active"]:
            await db.rollback()
            raise BusinessError("Преподаватель не найден или отключён.")
        if u["role"] != "teacher":
            await db.rollback()
            raise BusinessError("Выдавать ключи можно только преподавателям.")

        cur_self = await db.execute(
            "SELECT COUNT(*) AS cnt FROM keys WHERE current_holder_id = ? AND acquired_via = 'pickup'",
            (user_id,),
        )
        self_cnt = (await cur_self.fetchone())["cnt"]
        via_mode = "transfer" if self_cnt >= 1 else "pickup"

        await db.execute(
            "UPDATE keys SET status = 'issued', current_holder_id = ?, acquired_via = ?, issued_at = ?, pickup_confirmed = 1, pickup_confirmed_at = ? WHERE id = ?",
            (user_id, via_mode, ts, ts, key_id),
        )
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'admin_issue', ?, ?)
            """,
            (key_id, k["name"], user_id, f"{admin_label} выдал(а) ключ «{k['name']}» → {u['full_name']}", ts),
        )
        await db.commit()
    finally:
        await db.close()

    issue_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🤝 Передать",
                    callback_data=f"kact:{key_id}:transfer_pick",
                ),
                InlineKeyboardButton(
                    text="↩️ Сдать",
                    callback_data=f"kact:{key_id}:return_confirm",
                ),
            ],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
        ]
    )
    dm_sent = await send_teacher_dm(
        u["telegram_id"],
        (
            f"🔑 <b>Выдан ключ {html.escape(k['name'])}</b>\n"
            f"Выдал(а): {html.escape(admin_label)} · <code>{html.escape(format_short_time(ts))}</code>"
        ),
        reply_markup=issue_markup,
    )
    await notify_admin_pickup(
        key_name=k["name"],
        user_name=u["full_name"],
        username=u["telegram_username"],
        ts=ts,
        exclude_chat_ids=[u["telegram_id"]],
        self_pickup=False,
    )
    await realtime_manager.broadcast_event(
        "admin_issue",
        f"Ключ выдан из панели: «{k['name']}»",
        f"Получил(а): {u['full_name']}",
        key_name=k["name"],
    )
    return {"key_name": k["name"], "holder_name": u["full_name"], "dm_sent": dm_sent}


async def remind_key_holder(key_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT k.*, u.id AS holder_id, u.full_name AS holder_name, u.telegram_id AS holder_tg_id
            FROM keys k
            JOIN users u ON u.id = k.current_holder_id
            WHERE k.id = ?
            """,
            (key_id,),
        )
        row = await cur.fetchone()
        if not row:
            raise BusinessError("Ключ не выдан или не найден.")
        if row["status"] == "available":
            raise BusinessError("Ключ сейчас свободен.")

        elapsed = format_elapsed_short(row["issued_at"])
        elapsed_note = f" ({elapsed})" if elapsed else ""
        dm_text = (
            f"🔔 <b>Напоминание: {html.escape(row['name'])}</b>\n"
            f"У вас с <code>{html.escape(format_short_time(row['issued_at']))}</code>{elapsed_note}"
        )
        rem_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🤝 Передать",
                        callback_data=f"kact:{key_id}:transfer_pick",
                    ),
                    InlineKeyboardButton(
                        text=f"↩️ Сдать {row['name']}",
                        callback_data=f"kact:{key_id}:return_confirm",
                    ),
                ],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
            ]
        )
        dm_sent = await send_teacher_dm(row["holder_tg_id"], dm_text, reply_markup=rem_markup)
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, 'reminder', ?, ?)
            """,
            (
                key_id,
                row["name"],
                row["holder_id"],
                f"Администратор отправил напоминание по ключу «{row['name']}» → {row['holder_name']}"
                + (" (доставлено в Telegram)" if dm_sent else " (Telegram не привязан/бот офлайн)"),
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await realtime_manager.broadcast_event(
        "reminder",
        f"Напоминание: «{row['name']}»",
        f"Преподавателю {row['holder_name']}",
        key_name=row["name"],
    )
    return {"key_name": row["name"], "holder_name": row["holder_name"], "dm_sent": dm_sent}


async def remind_user_keys(user_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        cur_u = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        u = await cur_u.fetchone()
        if not u:
            raise BusinessError("Преподаватель не найден.")

        cur_k = await db.execute(
            "SELECT * FROM keys WHERE current_holder_id = ? ORDER BY issued_at ASC",
            (user_id,),
        )
        keys = [dict(r) for r in await cur_k.fetchall()]
        if not keys:
            raise BusinessError("У этого преподавателя сейчас нет ключей на руках.")

        lines = ["🔔 <b>Напоминание о ключах</b>"]
        for idx, item in enumerate(keys, start=1):
            elapsed = format_elapsed_short(item["issued_at"])
            elapsed_note = f" ({elapsed})" if elapsed else ""
            lines.append(
                f"{idx}. <code>{html.escape(item['name'])}</code> · <code>{html.escape(format_short_time(item['issued_at']))}</code>{elapsed_note}"
            )

        if len(keys) == 1 and keys[0]["status"] == "issued":
            only_key = keys[0]
            user_rem_markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🤝 Передать",
                            callback_data=f"kact:{only_key['id']}:transfer_pick",
                        ),
                        InlineKeyboardButton(
                            text=f"↩️ Сдать {only_key['name']}",
                            callback_data=f"kact:{only_key['id']}:return_confirm",
                        ),
                    ],
                    [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
                ]
            )
        else:
            user_rem_markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔑 Мои ключи", callback_data="menu:home")]
                ]
            )

        dm_sent = await send_teacher_dm(u["telegram_id"], "\n".join(lines), reply_markup=user_rem_markup)
        key_names = ", ".join(k["name"] for k in keys)
        await db.execute(
            """
            INSERT INTO audit_logs (key_name_snapshot, target_user_id, action, details, created_at)
            VALUES (?, ?, 'reminder', ?, ?)
            """,
            (
                key_names,
                user_id,
                f"Персональное напоминание преподавателю {u['full_name']} ({key_names})",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await realtime_manager.broadcast_event(
        "reminder",
        f"Напоминание преподавателю",
        f"{u['full_name']} ({len(keys)} ключ.)",
        key_name=key_names,
    )
    return {"holder_name": u["full_name"], "keys_count": len(keys), "dm_sent": dm_sent}


async def list_pending_returns() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT rr.*, k.name AS key_name, u.full_name AS holder_name, u.telegram_username AS holder_username
            FROM return_requests rr
            JOIN keys k ON k.id = rr.key_id
            JOIN users u ON u.id = rr.user_id
            WHERE rr.status = 'pending'
            ORDER BY rr.id ASC
            """
        )
        rows = [dict(r) for r in await cur.fetchall()]
        for r in rows:
            r["return_place_label"] = return_place_label(r.get("return_place"))
        return rows
    finally:
        await db.close()


async def list_unverified_returns(limit: int = 25) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT rr.*, k.name AS key_name, u.full_name AS holder_name, u.telegram_username AS holder_username
            FROM return_requests rr
            JOIN keys k ON k.id = rr.key_id
            JOIN users u ON u.id = rr.user_id
            WHERE rr.status = 'confirmed' AND rr.verified_by_admin = 0
            ORDER BY rr.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = [dict(r) for r in await cur.fetchall()]
        for r in rows:
            r["return_place_label"] = return_place_label(r.get("return_place"))
        return rows
    finally:
        await db.close()


async def admin_verify_return(
    return_id: int,
    admin_user_id: int | None = None,
    admin_label: str = "Администратор (веб-панель)",
) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur_rr = await db.execute(
            """
            SELECT rr.*, k.name AS key_name, u.full_name AS holder_name
            FROM return_requests rr
            JOIN keys k ON k.id = rr.key_id
            JOIN users u ON u.id = rr.user_id
            WHERE rr.id = ?
            """,
            (return_id,),
        )
        rr = await cur_rr.fetchone()
        if not rr:
            await db.rollback()
            raise BusinessError("Запись о возврате не найдена.")
        if rr["status"] != "confirmed":
            await db.rollback()
            raise BusinessError("Эту заявку ещё нужно подтвердить или отклонить в списке возвратов.")

        await db.execute(
            "UPDATE return_requests SET verified_by_admin = 1, admin_user_id = COALESCE(admin_user_id, ?) WHERE id = ?",
            (admin_user_id, return_id),
        )
        place_txt = return_place_label(rr["return_place"])
        await db.execute(
            """
            INSERT INTO audit_logs (key_id, key_name_snapshot, actor_user_id, target_user_id, action, details, created_at)
            VALUES (?, ?, ?, ?, 'return_confirm', ?, ?)
            """,
            (
                rr["key_id"],
                rr["key_name"],
                admin_user_id,
                rr["user_id"],
                f"{admin_label} проверил(а) ключ «{rr['key_name']}» после возврата ({rr['holder_name']} — {place_txt})",
                ts,
            ),
        )
        await db.commit()
    finally:
        await db.close()

    await realtime_manager.broadcast_event(
        "return_confirm",
        f"Возврат проверен: «{rr['key_name']}»",
        f"Сдал(а): {rr['holder_name']}",
        key_name=rr["key_name"],
    )
    return {"key_name": rr["key_name"], "holder_name": rr["holder_name"]}


async def send_eod_reminders(manual: bool = False) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT k.id, k.name, k.status, k.issued_at,
                   u.id AS holder_id, u.full_name AS holder_name, u.telegram_id AS holder_tg_id
            FROM keys k
            JOIN users u ON u.id = k.current_holder_id
            WHERE k.status IN ('issued', 'pending_return')
            ORDER BY k.issued_at ASC
            """
        )
        rows = [dict(r) for r in await cur.fetchall()]

        by_holder: dict[int, list[dict[str, Any]]] = {}
        for r in rows:
            by_holder.setdefault(r["holder_id"], []).append(r)

        sent_dms = 0
        notified_tg_ids: set[int] = set()
        for holder_items in by_holder.values():
            tg_id = holder_items[0]["holder_tg_id"]
            lines = ["⏰ <b>Конец дня — ключи на руках</b>"]
            for idx, item in enumerate(holder_items, start=1):
                st = "⏳ возврат" if item["status"] == "pending_return" else "🔑"
                elapsed = format_elapsed_short(item["issued_at"])
                elapsed_note = f" ({elapsed})" if elapsed else ""
                lines.append(
                    f"{idx}. {st} <code>{html.escape(item['name'])}</code> · <code>{html.escape(format_short_time(item['issued_at']))}</code>{elapsed_note}"
                )
            if len(holder_items) == 1 and holder_items[0]["status"] == "issued":
                only_k = holder_items[0]
                eod_markup = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="🤝 Передать",
                                callback_data=f"kact:{only_k['id']}:transfer_pick",
                            ),
                            InlineKeyboardButton(
                                text=f"↩️ Сдать {only_k['name']}",
                                callback_data=f"kact:{only_k['id']}:return_confirm",
                            ),
                        ],
                        [InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home")],
                    ]
                )
            else:
                eod_markup = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(text="🔑 Мои ключи", callback_data="menu:home")]
                    ]
                )
            if await send_teacher_dm(tg_id, "\n".join(lines), reply_markup=eod_markup):
                sent_dms += 1
                if tg_id is not None:
                    notified_tg_ids.add(int(tg_id))

        prefix = "Ручная проверка" if manual else "Вечернее напоминание"
        await db.execute(
            """
            INSERT INTO audit_logs (action, details, created_at)
            VALUES ('reminder', ?, ?)
            """,
            (f"{prefix}: открытых ключей — {len(rows)}, отправлено напоминаний в Telegram — {sent_dms}", ts),
        )
        await db.commit()
    finally:
        await db.close()

    await notify_admin_eod_summary(rows, ts, exclude_chat_ids=notified_tg_ids)
    await realtime_manager.broadcast_event(
        "reminder",
        "Массовое напоминание о возврате",
        f"Открытых ключей: {len(rows)}, отправлено в Telegram: {sent_dms}",
    )
    return {"unreturned_count": len(rows), "sent_dms": sent_dms, "timestamp": ts}


async def create_key(name: str, access_level: str) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise BusinessError("Название ключа не может быть пустым (например: 401 кабинет).")
    if access_level not in ("standard", "restricted"):
        raise BusinessError("Некорректный уровень доступа.")
    ts = now_iso()
    db = await get_db()
    try:
        cur = await db.execute("SELECT id FROM keys WHERE LOWER(name) = LOWER(?)", (clean_name,))
        if await cur.fetchone():
            raise BusinessError(f"Ключ «{clean_name}» уже существует.")
        cur_ins = await db.execute(
            "INSERT INTO keys (name, access_level, status, created_at) VALUES (?, ?, 'available', ?)",
            (clean_name, access_level, ts),
        )
        await db.commit()
        cur_res = await db.execute("SELECT * FROM keys WHERE id = ?", (cur_ins.lastrowid,))
        created = dict(await cur_res.fetchone())
    finally:
        await db.close()
    await realtime_manager.broadcast_event("key_created", f"Добавлен ключ «{created['name']}»", "", key_name=created["name"])
    return created


async def update_key(key_id: int, name: str, access_level: str) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise BusinessError("Название ключа не может быть пустым.")
    if access_level not in ("standard", "restricted"):
        raise BusinessError("Некорректный уровень доступа.")
    db = await get_db()
    try:
        cur = await db.execute("SELECT id FROM keys WHERE LOWER(name) = LOWER(?) AND id != ?", (clean_name, key_id))
        if await cur.fetchone():
            raise BusinessError(f"Ключ «{clean_name}» уже существует.")
        await db.execute("UPDATE keys SET name = ?, access_level = ? WHERE id = ?", (clean_name, access_level, key_id))
        await db.commit()
        cur_res = await db.execute("SELECT * FROM keys WHERE id = ?", (key_id,))
        row = await cur_res.fetchone()
        if not row:
            raise BusinessError("Ключ не найден.")
        updated = dict(row)
    finally:
        await db.close()
    await realtime_manager.broadcast_event("key_updated", f"Обновлён ключ «{updated['name']}»", "", key_name=updated["name"])
    return updated


async def delete_key(key_id: int) -> None:
    db = await get_db()
    try:
        cur = await db.execute("SELECT status, name FROM keys WHERE id = ?", (key_id,))
        row = await cur.fetchone()
        if not row:
            raise BusinessError("Ключ не найден.")
        if row["status"] != "available":
            raise BusinessError(f"Нельзя удалить ключ «{row['name']}», пока он не возвращён.")
        await db.execute("DELETE FROM keys WHERE id = ?", (key_id,))
        await db.commit()
        deleted_name = row["name"]
    finally:
        await db.close()
    await realtime_manager.broadcast_event("key_deleted", f"Удалён ключ «{deleted_name}»", "", key_name=deleted_name)


async def list_users() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT u.*,
                   GROUP_CONCAT(k.name, ', ') AS held_key_name,
                   COUNT(k.id) AS held_keys_count
            FROM users u
            LEFT JOIN keys k ON k.current_holder_id = u.id
            GROUP BY u.id
            ORDER BY CASE u.role WHEN 'admin' THEN 0 ELSE 1 END, u.full_name ASC
            """
        )
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def create_user(
    full_name: str,
    department: str,
    telegram_id: int | None,
    telegram_username: str | None,
    role: str,
    can_access_restricted: bool,
) -> dict[str, Any]:
    clean_name = full_name.strip()
    if not clean_name:
        raise BusinessError("ФИО преподавателя обязательно.")
    if role not in ("admin", "teacher"):
        raise BusinessError("Допустимые роли: admin или teacher.")
    clean_username = telegram_username.strip().lstrip("@").lower() if telegram_username else None
    if clean_username == "":
        clean_username = None
    if clean_username is not None and any(ch.isspace() for ch in clean_username):
        raise BusinessError("Telegram @username не должен содержать пробелы.")
    bind_code = generate_bind_code()
    ts = now_iso()

    db = await get_db()
    try:
        if telegram_id is not None:
            cur = await db.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
            if await cur.fetchone():
                raise BusinessError("Пользователь с таким Telegram ID уже существует.")
        if clean_username is not None:
            cur_un = await db.execute(
                "SELECT id, full_name FROM users WHERE LOWER(REPLACE(COALESCE(telegram_username, ''), '@', '')) = ?",
                (clean_username,),
            )
            dup = await cur_un.fetchone()
            if dup:
                raise BusinessError(
                    f"Telegram @username «@{clean_username}» уже занят сотрудником {dup['full_name']}."
                )
        cur_ins = await db.execute(
            """
            INSERT INTO users (full_name, department, telegram_id, telegram_username, bind_code, role, can_access_restricted, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                clean_name,
                department.strip(),
                telegram_id,
                clean_username,
                bind_code,
                role,
                1 if (can_access_restricted or role == "admin") else 0,
                ts,
            ),
        )
        await db.commit()
        cur_res = await db.execute("SELECT * FROM users WHERE id = ?", (cur_ins.lastrowid,))
        created_user = dict(await cur_res.fetchone())
    finally:
        await db.close()
    await realtime_manager.broadcast_event("user_created", f"Добавлен сотрудник", created_user["full_name"])
    return created_user


async def update_user(
    user_id: int,
    full_name: str,
    department: str,
    telegram_id: int | None,
    telegram_username: str | None,
    role: str,
    can_access_restricted: bool,
    is_active: bool,
) -> dict[str, Any]:
    clean_name = full_name.strip()
    if not clean_name:
        raise BusinessError("ФИО преподавателя обязательно.")
    if role not in ("admin", "teacher"):
        raise BusinessError("Допустимые роли: admin или teacher.")
    clean_username = telegram_username.strip().lstrip("@").lower() if telegram_username else None
    if clean_username == "":
        clean_username = None
    if clean_username is not None and any(ch.isspace() for ch in clean_username):
        raise BusinessError("Telegram @username не должен содержать пробелы.")

    db = await get_db()
    try:
        if telegram_id is not None:
            cur = await db.execute("SELECT id FROM users WHERE telegram_id = ? AND id != ?", (telegram_id, user_id))
            if await cur.fetchone():
                raise BusinessError("Этот Telegram ID уже привязан к другому пользователю.")
        if clean_username is not None:
            cur_un = await db.execute(
                "SELECT id, full_name FROM users WHERE LOWER(REPLACE(COALESCE(telegram_username, ''), '@', '')) = ? AND id != ?",
                (clean_username, user_id),
            )
            dup = await cur_un.fetchone()
            if dup:
                raise BusinessError(
                    f"Telegram @username «@{clean_username}» уже занят сотрудником {dup['full_name']}."
                )
        await db.execute(
            """
            UPDATE users
            SET full_name = ?, department = ?, telegram_id = ?, telegram_username = ?,
                role = ?, can_access_restricted = ?, is_active = ?
            WHERE id = ?
            """,
            (
                clean_name,
                department.strip(),
                telegram_id,
                clean_username,
                role,
                1 if (can_access_restricted or role == "admin") else 0,
                1 if is_active else 0,
                user_id,
            ),
        )
        await db.commit()
        cur_res = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur_res.fetchone()
        if not row:
            raise BusinessError("Пользователь не найден.")
        updated_user = dict(row)
    finally:
        await db.close()
    await realtime_manager.broadcast_event("user_updated", "Обновлён профиль", updated_user["full_name"])
    return updated_user


async def regenerate_user_bind_code(user_id: int) -> dict[str, Any]:
    new_code = generate_bind_code()
    db = await get_db()
    try:
        cur = await db.execute("SELECT id FROM users WHERE id = ?", (user_id,))
        if not await cur.fetchone():
            raise BusinessError("Пользователь не найден.")
        await db.execute("UPDATE users SET bind_code = ?, telegram_id = NULL WHERE id = ?", (new_code, user_id))
        await db.commit()
        cur_res = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        updated_user = dict(await cur_res.fetchone())
    finally:
        await db.close()
    await realtime_manager.broadcast_event("user_updated", "Сброшена привязка Telegram", updated_user["full_name"])
    return updated_user


async def delete_user(user_id: int) -> dict[str, Any]:
    ts = now_iso()
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = await cur.fetchone()
        if not user:
            await db.rollback()
            raise BusinessError("Сотрудник не найден.")

        cur_keys = await db.execute("SELECT name FROM keys WHERE current_holder_id = ?", (user_id,))
        held = [r["name"] for r in await cur_keys.fetchall()]
        if held:
            await db.rollback()
            raise BusinessError(
                f"Нельзя удалить сотрудника {user['full_name']}, пока у него на руках ключи: {', '.join(held)}."
            )

        if user["role"] == "admin":
            cur_adm = await db.execute(
                "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin' AND is_active = 1 AND id != ?",
                (user_id,),
            )
            other_admins = (await cur_adm.fetchone())["cnt"]
            if other_admins < 1:
                await db.rollback()
                raise BusinessError("Нельзя удалить последнего активного администратора.")

        await db.execute(
            """
            INSERT INTO audit_logs (action, details, created_at)
            VALUES ('user_deleted', ?, ?)
            """,
            (f"Администратор удалил(а) сотрудника: {user['full_name']}", ts),
        )
        await db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        await db.commit()
        deleted_name = user["full_name"]
    finally:
        await db.close()

    await realtime_manager.broadcast_event("user_deleted", "Удалён сотрудник", deleted_name)
    return {"ok": True, "full_name": deleted_name}


def _format_duration_between(start_iso: str | None, end_iso: str | None = None) -> tuple[int, str]:
    if not start_iso:
        return 0, "—"
    try:
        dt_start = datetime.strptime(start_iso, "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL_TZ)
        if end_iso:
            dt_end = datetime.strptime(end_iso, "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL_TZ)
        else:
            dt_end = datetime.now(LOCAL_TZ)
        secs = max(0, int((dt_end - dt_start).total_seconds()))
        mins = secs // 60
        if mins < 1:
            return secs, "< 1 мин"
        if mins < 60:
            return secs, f"{mins} мин"
        hours, rem_mins = divmod(mins, 60)
        if hours < 24:
            return secs, (f"{hours} ч {rem_mins} мин" if rem_mins else f"{hours} ч")
        days, rem_hours = divmod(hours, 24)
        return secs, (f"{days} д {rem_hours} ч" if rem_hours else f"{days} д")
    except ValueError:
        return 0, "—"


def _infer_place_from_text(text: str) -> tuple[str, str]:
    low = (text or "").lower()
    if "вахт" in low or "охран" in low:
        return "guard", RETURN_PLACE_LABELS["guard"]
    if "ключниц" in low:
        return "keybox", RETURN_PLACE_LABELS["keybox"]
    return "admin", RETURN_PLACE_LABELS["admin"]


def _extract_name_after_arrow(details: str) -> str:
    if "→" in details:
        return details.split("→", 1)[1].strip()
    return ""


def _extract_pickup_name(details: str) -> str:
    m = re.match(r"^(.*?)\s+взял\(а\)\s+ключ", details or "")
    return m.group(1).strip() if m else ""


def _extract_transfer_names(details: str) -> tuple[str, str]:
    m = re.match(
        r"^(.*?)\s+(?:подтвердил\(а\)\s+получение|получил\(а\))\s+ключа\s+«.*?»\s+от\s+(.*?)(?:\s*\(по запросу\))?$",
        details or "",
    )
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", ""


def _extract_ask_names(details: str) -> tuple[str, str]:
    m = re.match(r"^(.*?)\s+попросил\(а\)\s+ключ\s+«.*?»\s+у\s+(.*)$", details or "")
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", ""


def _extract_return_name(details: str) -> str:
    m = re.match(r"^(.*?)\s+(?:запросил\(а\)\s+возврат|сдал\(а\))\s+ключа", details or "")
    return m.group(1).strip() if m else ""


def _extract_confirm_holder(details: str) -> str:
    m = re.search(r"от\s+(.+)$", details or "")
    return m.group(1).strip() if m else ""


def _extract_force_holder(details: str) -> str:
    m = re.search(r"»\s*\(([^)]+)\)$", details or "")
    return m.group(1).strip() if m else ""


def _matches_period(iso_ts: str | None, period: str) -> bool:
    p = (period or "").strip().lower()
    if not p or p == "all":
        return True
    if not iso_ts:
        return False
    try:
        dt = datetime.strptime(iso_ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL_TZ)
    except ValueError:
        return True
    today = datetime.now(LOCAL_TZ).date()
    d = dt.date()
    if p == "today":
        return d == today
    if p == "yesterday":
        return d == (today - timedelta(days=1))
    if p == "7d":
        return d >= (today - timedelta(days=6))
    return True


async def list_audit_cycles(
    search: str = "",
    status_filter: str = "",
    person_filter: str = "",
    key_filter: str = "",
    period: str = "",
    limit: int = 150,
) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur_logs = await db.execute(
            """
            SELECT al.*,
                   u_actor.full_name AS actor_name,
                   u_actor.department AS actor_dept,
                   u_target.full_name AS target_name,
                   u_target.department AS target_dept,
                   k.access_level AS key_access_level
            FROM audit_logs al
            LEFT JOIN users u_actor ON u_actor.id = al.actor_user_id
            LEFT JOIN users u_target ON u_target.id = al.target_user_id
            LEFT JOIN keys k ON k.id = al.key_id
            WHERE al.key_id IS NOT NULL OR TRIM(al.key_name_snapshot) != ''
            ORDER BY al.id ASC
            """
        )
        logs = [dict(r) for r in await cur_logs.fetchall()]

        cur_keys = await db.execute(
            """
            SELECT k.*, u.full_name AS holder_name
            FROM keys k
            LEFT JOIN users u ON u.id = k.current_holder_id
            """
        )
        keys_by_id: dict[int, dict[str, Any]] = {}
        keys_by_name: dict[str, dict[str, Any]] = {}
        for r in await cur_keys.fetchall():
            d = dict(r)
            keys_by_id[d["id"]] = d
            keys_by_name[d["name"]] = d

        cur_rr = await db.execute(
            """
            SELECT rr.*, u.full_name AS holder_name
            FROM return_requests rr
            LEFT JOIN users u ON u.id = rr.user_id
            ORDER BY rr.id ASC
            """
        )
        rr_by_key: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
        for r in await cur_rr.fetchall():
            d = dict(r)
            rr_by_key.setdefault(("id", d["key_id"]), []).append(d)
    finally:
        await db.close()

    def _find_return_place(key_id: int | None, at_iso: str, hint_details: str) -> tuple[str, str]:
        if key_id is not None:
            candidates = rr_by_key.get(("id", key_id), [])
            best = None
            for rr in candidates:
                if rr.get("created_at") == at_iso or rr.get("resolved_at") == at_iso:
                    best = rr
                    break
            if best:
                place = best.get("return_place") or "admin"
                return place, return_place_label(place)
        return _infer_place_from_text(hint_details)

    cycles: list[dict[str, Any]] = []
    open_by_key: dict[str, dict[str, Any]] = {}
    last_closed_by_key: dict[str, dict[str, Any]] = {}

    def _key_bucket(log_row: dict[str, Any]) -> str:
        if log_row.get("key_id") is not None:
            return f"id:{log_row['key_id']}"
        return f"name:{log_row.get('key_name_snapshot') or ''}"

    def _start_cycle(
        log_row: dict[str, Any],
        taken_by: str,
        taken_via: str,
        pickup_confirmed: bool,
        pickup_confirmed_at: str | None,
    ) -> dict[str, Any]:
        bucket = _key_bucket(log_row)
        k_live = keys_by_id.get(log_row.get("key_id")) or keys_by_name.get(log_row.get("key_name_snapshot") or "")
        access_level = log_row.get("key_access_level") or (k_live.get("access_level") if k_live else "standard")
        via_labels = {
            "pickup": "Взял сам в боте",
            "admin_issue": "Выдал админ",
            "transfer": "По передаче",
        }
        cycle = {
            "cycle_id": f"c-{log_row['id']}",
            "key_id": log_row.get("key_id"),
            "key_name": log_row.get("key_name_snapshot") or (k_live["name"] if k_live else "—"),
            "access_level": access_level or "standard",
            "status": "active",
            "taken_by": taken_by or "Преподаватель",
            "taken_at": log_row["created_at"],
            "taken_via": taken_via,
            "taken_via_label": via_labels.get(taken_via, "Выдача"),
            "pickup_confirmed": pickup_confirmed,
            "pickup_confirmed_at": pickup_confirmed_at,
            "transfers": [],
            "pending_transfer_to": None,
            "pending_transfer_kind": None,
            "pending_return_id": None,
            "unverified_return_id": None,
            "current_holder": taken_by or "Преподаватель",
            "returned_by": None,
            "returned_at": None,
            "return_requested_at": None,
            "return_place": None,
            "return_place_label": None,
            "verified_by_admin": False,
            "verified_at": None,
            "last_activity_at": log_row["created_at"],
            "events": [
                {
                    "action": log_row["action"],
                    "at": log_row["created_at"],
                    "details": log_row["details"],
                }
            ],
        }
        open_by_key[bucket] = cycle
        cycles.append(cycle)
        return cycle

    for log_row in logs:
        act = log_row["action"]
        bucket = _key_bucket(log_row)
        key_name = log_row.get("key_name_snapshot") or ""
        if not key_name and log_row.get("key_id") is None:
            continue

        if act == "pickup":
            prev_open = open_by_key.get(bucket)
            if prev_open:
                prev_open["status"] = "force_returned"
                prev_open["returned_by"] = prev_open["current_holder"]
                prev_open["returned_at"] = log_row["created_at"]
                prev_open["return_place"] = "admin"
                prev_open["return_place_label"] = "Переоткрыт новой выдачей"
                last_closed_by_key[bucket] = prev_open
            actor = log_row.get("actor_name") or _extract_pickup_name(log_row["details"]) or "Преподаватель"
            _start_cycle(log_row, taken_by=actor, taken_via="pickup", pickup_confirmed=False, pickup_confirmed_at=None)

        elif act == "admin_issue":
            prev_open = open_by_key.get(bucket)
            if prev_open:
                prev_open["status"] = "force_returned"
                prev_open["returned_by"] = prev_open["current_holder"]
                prev_open["returned_at"] = log_row["created_at"]
                prev_open["return_place"] = "admin"
                prev_open["return_place_label"] = "Переоткрыт выдачей"
                last_closed_by_key[bucket] = prev_open
            target = log_row.get("target_name") or _extract_name_after_arrow(log_row["details"]) or "Преподаватель"
            _start_cycle(
                log_row,
                taken_by=target,
                taken_via="admin_issue",
                pickup_confirmed=True,
                pickup_confirmed_at=log_row["created_at"],
            )

        elif act == "pickup_confirm":
            c = open_by_key.get(bucket)
            if c:
                c["pickup_confirmed"] = True
                c["pickup_confirmed_at"] = log_row["created_at"]
                c["last_activity_at"] = log_row["created_at"]
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})

        elif act == "transfer_request":
            c = open_by_key.get(bucket)
            is_ask = "попросил(а) ключ" in (log_row["details"] or "")
            if is_ask:
                req_fb, hold_fb = _extract_ask_names(log_row["details"])
                req_name = log_row.get("actor_name") or req_fb
                hold_name = log_row.get("target_name") or hold_fb or "Преподаватель"
                if not c:
                    c = _start_cycle(log_row, taken_by=hold_name, taken_via="pickup", pickup_confirmed=True, pickup_confirmed_at=None)
                else:
                    c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
                c["pending_transfer_to"] = req_name or None
                c["pending_transfer_kind"] = "ask"
            else:
                if not c:
                    from_name = log_row.get("actor_name") or "Преподаватель"
                    c = _start_cycle(log_row, taken_by=from_name, taken_via="pickup", pickup_confirmed=True, pickup_confirmed_at=None)
                else:
                    c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
                to_name = log_row.get("target_name") or _extract_name_after_arrow(log_row["details"])
                c["pending_transfer_to"] = to_name or None
                c["pending_transfer_kind"] = "offer"
            c["last_activity_at"] = log_row["created_at"]

        elif act in ("transfer_decline", "transfer_cancel"):
            c = open_by_key.get(bucket)
            if c:
                c["pending_transfer_to"] = None
                c["pending_transfer_kind"] = None
                c["last_activity_at"] = log_row["created_at"]
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})

        elif act == "transfer_accept":
            to_fb, from_fb = _extract_transfer_names(log_row["details"])
            to_name = log_row.get("actor_name") or to_fb or "Коллега"
            from_name = log_row.get("target_name") or from_fb or "Преподаватель"
            c = open_by_key.get(bucket)
            if not c:
                c = _start_cycle(log_row, taken_by=from_name, taken_via="pickup", pickup_confirmed=True, pickup_confirmed_at=None)
            else:
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
            c["transfers"].append(
                {
                    "from_name": from_name,
                    "to_name": to_name,
                    "at": log_row["created_at"],
                }
            )
            c["pending_transfer_to"] = None
            c["pending_transfer_kind"] = None
            c["current_holder"] = to_name
            c["last_activity_at"] = log_row["created_at"]

        elif act == "return_request":
            actor = log_row.get("actor_name") or _extract_return_name(log_row["details"]) or "Преподаватель"
            place_code, place_lbl = _find_return_place(log_row.get("key_id"), log_row["created_at"], log_row["details"])
            c = open_by_key.get(bucket)
            if not c:
                c = _start_cycle(log_row, taken_by=actor, taken_via="pickup", pickup_confirmed=True, pickup_confirmed_at=None)
            else:
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
            c["status"] = "pending_return"
            c["return_requested_at"] = log_row["created_at"]
            c["return_place"] = place_code
            c["return_place_label"] = place_lbl
            c["current_holder"] = actor
            c["last_activity_at"] = log_row["created_at"]

        elif act == "return_reject":
            c = open_by_key.get(bucket)
            if c:
                c["status"] = "active"
                c["return_requested_at"] = None
                c["last_activity_at"] = log_row["created_at"]
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})

        elif act == "return_self":
            actor = log_row.get("actor_name") or _extract_return_name(log_row["details"]) or "Преподаватель"
            place_code, place_lbl = _find_return_place(log_row.get("key_id"), log_row["created_at"], log_row["details"])
            c = open_by_key.get(bucket)
            if not c:
                c = _start_cycle(log_row, taken_by=actor, taken_via="pickup", pickup_confirmed=True, pickup_confirmed_at=None)
            else:
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
            c["status"] = "returned_self"
            c["returned_by"] = actor
            c["returned_at"] = log_row["created_at"]
            c["return_place"] = place_code
            c["return_place_label"] = place_lbl
            c["last_activity_at"] = log_row["created_at"]
            open_by_key.pop(bucket, None)
            last_closed_by_key[bucket] = c

        elif act == "return_confirm":
            is_post_self_verify = "проверил(а) ключ" in (log_row["details"] or "")
            c = open_by_key.get(bucket)
            if c and not is_post_self_verify:
                holder = log_row.get("target_name") or _extract_confirm_holder(log_row["details"]) or c["current_holder"]
                place_code = c.get("return_place")
                place_lbl = c.get("return_place_label")
                if not place_code:
                    place_code, place_lbl = _find_return_place(log_row.get("key_id"), log_row["created_at"], log_row["details"])
                c["status"] = "returned"
                c["returned_by"] = holder
                c["returned_at"] = log_row["created_at"]
                c["return_place"] = place_code
                c["return_place_label"] = place_lbl
                c["verified_by_admin"] = True
                c["verified_at"] = log_row["created_at"]
                c["last_activity_at"] = log_row["created_at"]
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
                open_by_key.pop(bucket, None)
                last_closed_by_key[bucket] = c
            else:
                prev = last_closed_by_key.get(bucket)
                if prev:
                    prev["verified_by_admin"] = True
                    prev["verified_at"] = log_row["created_at"]
                    prev["last_activity_at"] = log_row["created_at"]
                    prev["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})

        elif act == "admin_force_return":
            holder = log_row.get("target_name") or _extract_force_holder(log_row["details"])
            c = open_by_key.get(bucket)
            if not c:
                c = _start_cycle(
                    log_row,
                    taken_by=holder or "Преподаватель",
                    taken_via="pickup",
                    pickup_confirmed=True,
                    pickup_confirmed_at=None,
                )
            else:
                c["events"].append({"action": act, "at": log_row["created_at"], "details": log_row["details"]})
            c["status"] = "force_returned"
            c["returned_by"] = holder or c["current_holder"]
            c["returned_at"] = log_row["created_at"]
            c["return_place"] = "admin"
            c["return_place_label"] = "Закрыто админом"
            c["verified_by_admin"] = True
            c["verified_at"] = log_row["created_at"]
            c["last_activity_at"] = log_row["created_at"]
            open_by_key.pop(bucket, None)
            last_closed_by_key[bucket] = c

    status_labels = {
        "active": "На руках",
        "pending_return": "На возврате",
        "returned": "Сдан и подтверждён",
        "returned_self": "Сдан (свободный)",
        "force_returned": "Закрыт админом",
    }

    for c in cycles:
        k_live = keys_by_id.get(c["key_id"]) if c["key_id"] is not None else keys_by_name.get(c["key_name"])
        if c["status"] in ("active", "pending_return") and k_live and c is open_by_key.get(
            f"id:{k_live['id']}" if c["key_id"] is not None else f"name:{c['key_name']}"
        ):
            c["pickup_confirmed"] = bool(k_live.get("pickup_confirmed", 1))
            if k_live.get("pickup_confirmed_at"):
                c["pickup_confirmed_at"] = k_live["pickup_confirmed_at"]

        if c["status"] == "pending_return" and c["key_id"] is not None:
            for rr in reversed(rr_by_key.get(("id", c["key_id"]), [])):
                if rr.get("status") == "pending" and rr.get("created_at") == c.get("return_requested_at"):
                    c["pending_return_id"] = rr["id"]
                    break
        elif c["status"] == "returned_self" and not c["verified_by_admin"] and c["key_id"] is not None:
            for rr in reversed(rr_by_key.get(("id", c["key_id"]), [])):
                if rr.get("status") == "confirmed" and not rr.get("verified_by_admin") and (
                    rr.get("resolved_at") == c.get("returned_at") or rr.get("created_at") == c.get("returned_at")
                ):
                    c["unverified_return_id"] = rr["id"]
                    break

        transfers = c["transfers"]
        c["transfer_count"] = len(transfers)
        if transfers:
            c["last_transfer_from"] = transfers[-1]["from_name"]
            c["last_transfer_to"] = transfers[-1]["to_name"]
            c["last_transfer_at"] = transfers[-1]["at"]
        else:
            c["last_transfer_from"] = None
            c["last_transfer_to"] = None
            c["last_transfer_at"] = None

        dur_secs, dur_lbl = _format_duration_between(c["taken_at"], c["returned_at"])
        c["duration_seconds"] = dur_secs
        c["duration_label"] = dur_lbl
        c["status_label"] = status_labels.get(c["status"], c["status"])

        parts: list[str] = []
        for candidate in [c["taken_by"], c["current_holder"], c["returned_by"], c["pending_transfer_to"]]:
            if candidate and candidate not in parts:
                parts.append(candidate)
        for tx in transfers:
            for p in (tx.get("from_name"), tx.get("to_name")):
                if p and p not in parts:
                    parts.append(p)
        c["participants"] = parts

    # Order newest first (active/recent at top by taken_at/cycle order)
    cycles.reverse()

    q = search.strip().lower()
    pf = person_filter.strip().lower()
    kf = key_filter.strip().lower()
    sf = status_filter.strip().lower()
    per = period.strip().lower()

    result: list[dict[str, Any]] = []
    for c in cycles:
        if per and not (_matches_period(c["taken_at"], per) or _matches_period(c["last_activity_at"], per)):
            continue
        if sf == "active" and c["status"] not in ("active", "pending_return"):
            continue
        elif sf == "transferred" and c["transfer_count"] == 0:
            continue
        elif sf == "returned" and c["status"] not in ("returned", "returned_self", "force_returned"):
            continue
        elif sf == "attention" and not (
            c["status"] == "pending_return"
            or (c["status"] == "returned_self" and not c["verified_by_admin"])
            or (c["status"] == "active" and not c["pickup_confirmed"])
        ):
            continue
        elif sf in ("pending_return", "returned_self", "force_returned") and c["status"] != sf:
            continue

        if kf and c["key_name"].lower() != kf:
            continue

        if pf and not any(pf == p.lower() for p in c["participants"]):
            continue

        if q:
            haystack_parts = [
                c["key_name"],
                c["taken_by"],
                c["returned_by"] or "",
                c["current_holder"] or "",
                c["return_place_label"] or "",
                " ".join(f"{t['from_name']} {t['to_name']}" for t in c["transfers"]),
            ]
            if not any(q in h.lower() for h in haystack_parts if h):
                continue

        result.append(c)
        if len(result) >= limit:
            break

    return result


async def list_audit_logs(
    action: str = "",
    search: str = "",
    person: str = "",
    key_name: str = "",
    period: str = "",
    limit: int = 120,
) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        clauses = ["1=1"]
        params: list[Any] = []
        if action:
            clauses.append("al.action = ?")
            params.append(action)
        if key_name:
            clauses.append("LOWER(al.key_name_snapshot) = LOWER(?)")
            params.append(key_name)
        if person:
            p_like = f"%{person.lower()}%"
            clauses.append(
                "(LOWER(COALESCE(u_actor.full_name, '')) = LOWER(?) OR LOWER(COALESCE(u_target.full_name, '')) = LOWER(?) OR LOWER(al.details) LIKE ?)"
            )
            params.extend([person, person, p_like])
        if search:
            clauses.append("(LOWER(al.key_name_snapshot) LIKE ? OR LOWER(al.details) LIKE ?)")
            q = f"%{search.lower()}%"
            params.extend([q, q])
        fetch_limit = max(limit, 1000) if (period and period != "all") else limit
        params.append(fetch_limit)
        sql = f"""
            SELECT al.*,
                   u_actor.full_name AS actor_name,
                   u_target.full_name AS target_name
            FROM audit_logs al
            LEFT JOIN users u_actor ON u_actor.id = al.actor_user_id
            LEFT JOIN users u_target ON u_target.id = al.target_user_id
            WHERE {' AND '.join(clauses)}
            ORDER BY al.id DESC
            LIMIT ?
        """
        cur = await db.execute(sql, params)
        rows = [dict(r) for r in await cur.fetchall()]
        if period and period != "all":
            rows = [r for r in rows if _matches_period(r.get("created_at"), period)]
        return rows[:limit]
    finally:
        await db.close()


async def export_audit_csv(
    mode: str = "cycles",
    search: str = "",
    status_filter: str = "",
    person_filter: str = "",
    key_filter: str = "",
    period: str = "",
    action: str = "",
) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    if mode == "events":
        rows = await list_audit_logs(
            action=action,
            search=search,
            person=person_filter,
            key_name=key_filter,
            period=period,
            limit=1000,
        )
        writer.writerow(["ID", "Время", "Операция", "Ключ", "Инициатор", "Получатель", "Описание"])
        for r in rows:
            writer.writerow([
                r["id"],
                r["created_at"],
                r["action"],
                r["key_name_snapshot"],
                r.get("actor_name") or "",
                r.get("target_name") or "",
                r["details"],
            ])
        return output.getvalue()

    cycles = await list_audit_cycles(
        search=search,
        status_filter=status_filter,
        person_filter=person_filter,
        key_filter=key_filter,
        period=period,
        limit=1000,
    )
    writer.writerow([
        "№",
        "Ключ",
        "Статус",
        "Кто взял",
        "Способ взятия",
        "Время взятия",
        "Кому передал",
        "Время передачи",
        "Кто сдал",
        "Время сдачи",
        "Место возврата",
        "Длительность",
    ])
    for idx, c in enumerate(cycles, start=1):
        tx_people = "; ".join(f"{t['from_name']} → {t['to_name']}" for t in c["transfers"])
        tx_times = "; ".join(t["at"] for t in c["transfers"])
        writer.writerow([
            idx,
            c["key_name"],
            c["status_label"],
            c["taken_by"],
            c["taken_via_label"],
            c["taken_at"],
            tx_people or "—",
            tx_times or "—",
            c["returned_by"] or ("На руках: " + (c["current_holder"] or "—")),
            c["returned_at"] or "—",
            c["return_place_label"] or "—",
            c["duration_label"],
        ])
    return output.getvalue()


async def list_admin_notifications(limit: int = 40) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT * FROM admin_notifications ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def get_settings_dict() -> dict[str, str]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT key, value FROM settings WHERE key != 'admin_password_hash'")
        return {r["key"]: r["value"] for r in await cur.fetchall()}
    finally:
        await db.close()


async def update_settings(
    admin_chat_id: str,
    eod_reminder_time: str,
    require_return_confirm: bool = True,
) -> dict[str, str]:
    clean_time = eod_reminder_time.strip()
    parts = clean_time.split(":")
    if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        raise BusinessError("Укажите время напоминания в формате ЧЧ:ММ (например, 19:00).")
    hh, mm = int(parts[0]), int(parts[1])
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise BusinessError("Некорректное время (часы 00–23, минуты 00–59).")
    formatted_time = f"{hh:02d}:{mm:02d}"
    confirm_val = "1" if require_return_confirm else "0"

    db = await get_db()
    try:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_chat_id', ?)",
            (admin_chat_id.strip(),),
        )
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('eod_reminder_time', ?)",
            (formatted_time,),
        )
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('require_return_confirm', ?)",
            (confirm_val,),
        )
        await db.commit()
    finally:
        await db.close()
    res = await get_settings_dict()
    await realtime_manager.broadcast_event("settings_updated", "Обновлены настройки бота", f"Напоминание: {formatted_time}")
    return res
