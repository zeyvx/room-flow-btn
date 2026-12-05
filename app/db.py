from __future__ import annotations

import os
import secrets
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import aiosqlite

DB_PATH = os.getenv("ROOMFLOW_DB_PATH", "roomflow.db")


def _load_local_tz():
    tz_name = os.getenv("ROOMFLOW_TZ", "Asia/Tashkent")
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return timezone(timedelta(hours=5), name=tz_name)


LOCAL_TZ = _load_local_tz()


def now_iso() -> str:
    return datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")


def format_short_time(iso_ts: str | None) -> str:
    if not iso_ts:
        return "—"
    try:
        dt = datetime.strptime(iso_ts, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%H:%M · %d.%m")
    except ValueError:
        return iso_ts


def format_elapsed_short(iso_ts: str | None) -> str:
    if not iso_ts:
        return ""
    try:
        dt = datetime.strptime(iso_ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL_TZ)
        delta = datetime.now(LOCAL_TZ) - dt
        total_mins = max(0, int(delta.total_seconds() // 60))
        if total_mins < 1:
            return "только что"
        if total_mins < 60:
            return f"{total_mins} мин"
        hours, mins = divmod(total_mins, 60)
        if hours < 24:
            return f"{hours} ч {mins} мин" if mins else f"{hours} ч"
        days, rem_hours = divmod(hours, 24)
        return f"{days} д {rem_hours} ч" if rem_hours else f"{days} д"
    except ValueError:
        return ""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON;")
    return db


async def init_db() -> None:
    db = await get_db()
    try:
        await db.execute("PRAGMA journal_mode = WAL;")
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                department TEXT NOT NULL DEFAULT '',
                telegram_id INTEGER UNIQUE,
                telegram_username TEXT,
                bind_code TEXT UNIQUE,
                role TEXT NOT NULL CHECK(role IN ('admin', 'teacher')) DEFAULT 'teacher',
                can_access_restricted INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                last_menu_msg_id INTEGER,
                bot_ui_state TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                access_level TEXT NOT NULL CHECK(access_level IN ('standard', 'restricted')) DEFAULT 'standard',
                status TEXT NOT NULL CHECK(status IN ('available', 'issued', 'pending_return')) DEFAULT 'available',
                current_holder_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                acquired_via TEXT NOT NULL CHECK(acquired_via IN ('pickup', 'transfer')) DEFAULT 'pickup',
                issued_at TEXT,
                pickup_confirmed INTEGER NOT NULL DEFAULT 1,
                pickup_confirmed_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS transfer_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_id INTEGER NOT NULL REFERENCES keys(id) ON DELETE CASCADE,
                from_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                to_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                sender_confirmed INTEGER NOT NULL DEFAULT 1,
                initiated_by TEXT NOT NULL DEFAULT 'sender',
                status TEXT NOT NULL CHECK(status IN ('pending', 'accepted', 'declined', 'cancelled')) DEFAULT 'pending',
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE TABLE IF NOT EXISTS return_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_id INTEGER NOT NULL REFERENCES keys(id) ON DELETE CASCADE,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                return_place TEXT NOT NULL DEFAULT 'admin',
                status TEXT NOT NULL CHECK(status IN ('pending', 'confirmed', 'rejected')) DEFAULT 'pending',
                verified_by_admin INTEGER NOT NULL DEFAULT 0,
                admin_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_id INTEGER REFERENCES keys(id) ON DELETE SET NULL,
                key_name_snapshot TEXT NOT NULL DEFAULT '',
                actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                target_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                html_body TEXT NOT NULL,
                delivered_telegram INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        # Safe migrations for pre-existing databases
        cur_ucols = await db.execute("PRAGMA table_info(users)")
        ucols = {r["name"] for r in await cur_ucols.fetchall()}
        if "last_menu_msg_id" not in ucols:
            await db.execute("ALTER TABLE users ADD COLUMN last_menu_msg_id INTEGER")
        if "bot_ui_state" not in ucols:
            await db.execute("ALTER TABLE users ADD COLUMN bot_ui_state TEXT")

        cur_kcols = await db.execute("PRAGMA table_info(keys)")
        kcols = {r["name"] for r in await cur_kcols.fetchall()}
        if "acquired_via" not in kcols:
            await db.execute("ALTER TABLE keys ADD COLUMN acquired_via TEXT NOT NULL DEFAULT 'pickup'")
        if "pickup_confirmed" not in kcols:
            await db.execute("ALTER TABLE keys ADD COLUMN pickup_confirmed INTEGER NOT NULL DEFAULT 1")
        if "pickup_confirmed_at" not in kcols:
            await db.execute("ALTER TABLE keys ADD COLUMN pickup_confirmed_at TEXT")

        cur_tcols = await db.execute("PRAGMA table_info(transfer_requests)")
        tcols = {r["name"] for r in await cur_tcols.fetchall()}
        if "sender_confirmed" not in tcols:
            await db.execute("ALTER TABLE transfer_requests ADD COLUMN sender_confirmed INTEGER NOT NULL DEFAULT 1")
        if "initiated_by" not in tcols:
            await db.execute("ALTER TABLE transfer_requests ADD COLUMN initiated_by TEXT NOT NULL DEFAULT 'sender'")

        cur_rcols = await db.execute("PRAGMA table_info(return_requests)")
        rcols = {r["name"] for r in await cur_rcols.fetchall()}
        if "return_place" not in rcols:
            await db.execute("ALTER TABLE return_requests ADD COLUMN return_place TEXT NOT NULL DEFAULT 'admin'")
        if "verified_by_admin" not in rcols:
            await db.execute("ALTER TABLE return_requests ADD COLUMN verified_by_admin INTEGER NOT NULL DEFAULT 0")

        # Enforce unique non-empty telegram_username when existing data permits
        try:
            await db.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
                ON users(LOWER(REPLACE(telegram_username, '@', '')))
                WHERE telegram_username IS NOT NULL AND TRIM(telegram_username) != ''
                """
            )
        except Exception:
            pass

        # Default settings
        default_eod = os.getenv("EOD_REMINDER_TIME", "19:00")
        default_admin_chat = os.getenv("ADMIN_CHAT_ID", "")
        await db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('eod_reminder_time', ?)",
            (default_eod,),
        )
        await db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_chat_id', ?)",
            (default_admin_chat,),
        )
        await db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('last_reminder_date', '')",
        )
        await db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('require_return_confirm', '1')",
        )

        await db.commit()
    finally:
        await db.close()


def generate_bind_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(6))
