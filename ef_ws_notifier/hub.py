"""Per-session WebSocket connection registry.

Decoupled from FastAPI: it accepts any object with an async ``send_json``,
which keeps it unit-testable without a real socket. push() fans a message out
to every connection of a session and prunes connections that fail to send.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("ws_notifier.hub")


class ConnectionHub:
    def __init__(self) -> None:
        self._by_session: dict[str, set[Any]] = {}

    def register(self, session_id: str, ws: Any) -> None:
        self._by_session.setdefault(session_id, set()).add(ws)

    def unregister(self, session_id: str, ws: Any) -> None:
        conns = self._by_session.get(session_id)
        if not conns:
            return
        conns.discard(ws)
        if not conns:
            self._by_session.pop(session_id, None)

    def connection_count(self, session_id: str) -> int:
        return len(self._by_session.get(session_id, ()))

    async def push(self, session_id: str, message: dict) -> int:
        """Send ``message`` to every connection of the session. Returns how many
        deliveries succeeded; prunes connections that raised."""
        conns = list(self._by_session.get(session_id, ()))
        delivered = 0
        for ws in conns:
            try:
                await ws.send_json(message)
                delivered += 1
            except Exception as exc:  # noqa: BLE001
                logger.debug("dropping dead ws for session=%s: %s", session_id, exc)
                self.unregister(session_id, ws)
        return delivered
