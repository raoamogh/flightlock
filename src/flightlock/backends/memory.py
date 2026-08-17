"""In-memory backend: the default, zero dependency storage layer.

Stores values in a plain dict with per key expiry timestamps. Thread-safe
via a single lock, since multiple threads (leader + followers, or unrelated
keys) may read/write concurrently.

Not shared across processes, this backend is process-local, which is fine
for a single-process app or for local development, but for multi-process
deployments you'd reach for the Redis backend instead.
"""

from __future__ import annotations

import threading
import time
from typing import Any

from flightlock.backends.base import Backend


class MemoryBackend(Backend):
    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, float]] = {} #key -> (val, exp_at)
        self._lock = threading.Lock()

    def get(self, key:str) -> Any:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            val, exp_at = entry
            if time.monotonic() >= exp_at:
                del self._store[key]
                return None
            return val

    def set(self, key: str, val: Any, ttl: float) -> None:
        with self._lock:
            self._store[key]= (val, time.monotonic() + ttl)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def exists(self, key: str) -> bool:
        return self.get(key) is not None

