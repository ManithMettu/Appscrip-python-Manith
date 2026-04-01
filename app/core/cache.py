from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Dict, Generic, Optional, TypeVar


T = TypeVar("T")


@dataclass
class CacheEntry(Generic[T]):
    value: T
    expires_at: float


class TTLCache(Generic[T]):
    """
    Simple in-memory TTL cache (no database).
    """

    def __init__(self, ttl_seconds: int) -> None:
        self.ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()
        self._store: Dict[str, CacheEntry[T]] = {}

    async def get(self, key: str) -> Optional[T]:
        now = time.time()
        async with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            if entry.expires_at <= now:
                self._store.pop(key, None)
                return None
            return entry.value

    async def set(self, key: str, value: T) -> None:
        now = time.time()
        async with self._lock:
            self._store[key] = CacheEntry(value=value, expires_at=now + self.ttl_seconds)
            self._cleanup_locked(now)

    def _cleanup_locked(self, now: float) -> None:
        expired = [k for k, v in self._store.items() if v.expires_at <= now]
        for k in expired:
            self._store.pop(k, None)

