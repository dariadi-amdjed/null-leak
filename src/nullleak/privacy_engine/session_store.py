"""Temporary per-request placeholder mappings."""

from __future__ import annotations

from threading import RLock
from uuid import uuid4


class SessionStore:
    """Process-local store; production deployments should use Redis with a TTL."""

    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, str]] = {}
        self._lock = RLock()

    def create(self, mapping: dict[str, str]) -> str:
        session_id = str(uuid4())
        with self._lock:
            self._sessions[session_id] = dict(mapping)
        return session_id

    def get(self, session_id: str) -> dict[str, str]:
        with self._lock:
            return dict(self._sessions[session_id])

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)


session_store = SessionStore()
