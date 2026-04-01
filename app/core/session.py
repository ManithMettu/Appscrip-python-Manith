from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass
from typing import Dict


SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "3600"))


@dataclass
class SessionInfo:
    session_id: str
    created_at: float
    last_seen_at: float
    request_count: int = 0


class InMemorySessionStore:
    """
    In-memory session tracking (no database).
    """

    def __init__(self, ttl_seconds: int = SESSION_TTL_SECONDS) -> None:
        self.ttl_seconds = ttl_seconds
        self._sessions: Dict[str, SessionInfo] = {}
        self._lock = asyncio.Lock()

    async def touch(self, session_id: str) -> SessionInfo:
        now = time.time()

        async with self._lock:
            info = self._sessions.get(session_id)
            if info is None:
                info = SessionInfo(
                    session_id=session_id,
                    created_at=now,
                    last_seen_at=now,
                    request_count=1,
                )
                self._sessions[session_id] = info
                # Opportunistic cleanup to keep memory bounded.
                self._cleanup_locked(now)
                return info

            # If the session has aged out, re-create it.
            if now - info.created_at > self.ttl_seconds:
                info.created_at = now
                info.last_seen_at = now
                info.request_count = 1
            else:
                info.last_seen_at = now
                info.request_count += 1

            self._cleanup_locked(now)
            return info

    def _cleanup_locked(self, now: float) -> None:
        cutoff = now - self.ttl_seconds
        expired = [sid for sid, s in self._sessions.items() if s.created_at < cutoff]
        for sid in expired:
            self._sessions.pop(sid, None)

