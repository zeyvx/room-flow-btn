from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from app.db import LOCAL_TZ, get_db
from app.services import send_eod_reminders

logger = logging.getLogger("roomflow.scheduler")


async def eod_reminder_loop() -> None:
    logger.info("EOD reminder scheduler started.")
    while True:
        try:
            now = datetime.now(LOCAL_TZ)
            today_str = now.strftime("%Y-%m-%d")
            current_hhmm = now.strftime("%H:%M")

            db = await get_db()
            try:
                cur_t = await db.execute("SELECT value FROM settings WHERE key = 'eod_reminder_time'")
                row_t = await cur_t.fetchone()
                target_hhmm = row_t["value"] if row_t else "19:00"

                cur_d = await db.execute("SELECT value FROM settings WHERE key = 'last_reminder_date'")
                row_d = await cur_d.fetchone()
                last_date = row_d["value"] if row_d else ""
            finally:
                await db.close()

            if last_date != today_str and current_hhmm >= target_hhmm:
                db_mark = await get_db()
                try:
                    await db_mark.execute(
                        "INSERT OR REPLACE INTO settings (key, value) VALUES ('last_reminder_date', ?)",
                        (today_str,),
                    )
                    await db_mark.commit()
                finally:
                    await db_mark.close()
                await send_eod_reminders(manual=False)
                logger.info("Sent automatic EOD reminders for %s", today_str)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Error in EOD reminder loop: %s", exc)

        await asyncio.sleep(30)
