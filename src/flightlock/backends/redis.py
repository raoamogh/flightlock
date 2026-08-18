"""Redis backend: shared, multi-process/multi-machine storage.

Unlike MemoryBackend (process-local), this backend stores values in Redis,
so multiple processes or machines running the same @cached() function can
share the same cache. Note: this does NOT mean stampede protection is
shared across processes -- SingleFlightGroup's lock is still in-process
only. Cross-process stampede protection would need a distributed lock
(e.g. Redis SETNX), which is out of scope for v0.1 -- see README roadmap.
"""

from __future__ import annotations

import pickle
from typing import Any

from flightlock.backends.base import Backend
from flightlock.exceptions import BackendError

try:
    import redis as redis_client
except ImportError as exc:
    raise ImportError(
        "RedisBackend requires the 'redis' package. "
        "Install it with: pip install flightlock[redis]"
    ) from exc


class RedisBackend(Backend):
    """Stores cached values in Redis.

    Values are serialized with pickle before storage, so any picklable
    Python object can be cached (not just strings/JSON-safe types).
    """
    def __init__(
            self,
            host: str = 'localhost',
            port: int = 6379,
            db: int = 0,
            client: Any = None,
    ) -> None:
        """
        Args:
            host, port, db: connection details, used only if `client` is
                not provided.
            client: an existing redis.Redis instance to use instead of
                creating a new one (useful for connection pooling/reuse
                across multiple RedisBackend instances, or for testing
                with a fake client).
        """
        self._client = client if client is not None else redis_client.Redis(
            host=host, port=port, db=db
        )

    def get(self, key: str) -> Any:
        try:
            raw = self._client.get(key)
        except redis_client.RedisError as exc:
            raise BackendError(f"Redis GET failed for key {key!r}: {exc}") from exc

        if raw is None:
            return None
        return pickle.loads(raw)

    def set(self, key: str, val: Any, ttl: float) -> None:
        try:
            raw = pickle.dumps(val)
            # Redis EX requires an integer number of seconds; round up so
            # we never expire *earlier* than the caller asked for.
            self._client.set(key, raw, ex=max(1, int(ttl) + (1 if ttl % 1 else 0)))
        except redis_client.RedisError as exc:
            raise BackendError(f"Redis SET failed for key {key!r}: {exc}") from exc

    def delete(self, key: str) -> None:
        try:
            self._client.delete(key)
        except redis_client.RedisError as exc:
            raise BackendError(f"Redis DELETE failed for key {key!r}: {exc}") from exc

    def exists(self, key: str) -> bool:
        try:
            return bool(self._client.exists(key))
        except redis_client.RedisError as exc:
            raise BackendError(f"Redis EXISTS failed for key {key!r}: {exc}") from exc
