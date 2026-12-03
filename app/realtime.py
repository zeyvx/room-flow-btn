from __future__ import annotations

import logging
from typing import Any

from fastapi import WebSocket

from app.db import now_iso

logger = logging.getLogger("roomflow.realtime")


class RealtimeManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    def count(self) -> int:
        return len(self._connections)

    async def broadcast_event(
        self,
        event_type: str,
        title: str,
        details: str = "",
        key_name: str = "",
        extra: dict[str, Any] | None = None,
    ) -> None:
        if not self._connections:
            return

        payload: dict[str, Any] = {
            "type": "event",
            "event_type": event_type,
            "title": title,
            "details": details,
            "key_name": key_name,
            "timestamp": now_iso(),
            "extra": extra or {},
        }

        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_json(payload)
            except Exception as exc:
                logger.debug("Removing closed WebSocket client: %s", exc)
                dead.append(ws)

        for ws in dead:
            self._connections.discard(ws)


realtime_manager = RealtimeManager()
