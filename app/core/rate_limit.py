from __future__ import annotations

import asyncio
import os
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict


RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "20"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))


@dataclass(frozen=True)
class RateLimitConfig:
    max_requests: int = RATE_LIMIT_MAX_REQUESTS
    window_seconds: int = RATE_LIMIT_WINDOW_SECONDS


class RateLimitExceeded(Exception):
    def __init__(self, retry_after_seconds: float) -> None:
        self.retry_after_seconds = max(0.0, retry_after_seconds)
        super().__init__("Rate limit exceeded")


class InMemoryRateLimiter:
    """
    In-memory rate limiter keyed by session_id.

    Uses a sliding window implemented with per-session timestamp deques.
    """

    def __init__(self, config: RateLimitConfig = RateLimitConfig()) -> None:
        self.config = config
        self._events: Dict[str, Deque[float]] = {}
        self._lock = asyncio.Lock()

    async def check(self, session_id: str) -> None:
        now = time.time()

        async with self._lock:
            window_start = now - self.config.window_seconds
            events = self._events.get(session_id)
            if events is None:
                events = deque()
                self._events[session_id] = events

            while events and events[0] < window_start:
                events.popleft()

            if len(events) >= self.config.max_requests:
                # Retry-after: time until the oldest event leaves the window.
                oldest = events[0]
                retry_after = (oldest + self.config.window_seconds) - now
                raise RateLimitExceeded(retry_after_seconds=retry_after)

            events.append(now)

