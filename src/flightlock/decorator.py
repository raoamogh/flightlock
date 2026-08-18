"""The public @cached() decorator — flightlock's primary user-facing API.

Wires together a Backend (storage) and a SingleFlightGroup (stampede
protection) into one decorator. Each decorated function gets its own
Backend instance and its own SingleFlightGroup, created once at decoration
time and closed over by the wrapper -- these are NOT shared globally
across different decorated functions, so two unrelated @cached() functions
never interfere with each other's keys or locks.
"""

from __future__ import annotations

import functools
import hashlib
from typing import Any, Callable

from flightlock.backends.base import Backend
from flightlock.backends.memory import MemoryBackend
from flightlock.core import SingleFlightGroup
from flightlock.jitter import apply_jitter


def cached(
        ttl: float,
        backend: Backend | None = None,
        key_fn: Callable[..., str] | None = None,
        jitter: bool = True,
        jitter_spread: float = 0.1,
) -> Callable:
    """Cache a function's return value, with stampede protection.

    Args:
        ttl: seconds before a cached value is considered stale.
        backend: a Backend instance to store values in. Defaults to a
            fresh, private MemoryBackend for this function.
        key_fn: optional function to build the cache key from the wrapped
            function's arguments (same *args, **kwargs signature). Defaults
            to a SHA-256 hash of the function's qualified name plus its
            arguments' repr.
        jitter: whether to randomize actual TTL slightly to avoid many
            keys expiring in the same instant. Default True.
        jitter_spread: fraction of ttl to jitter by, in either direction.
            Only used if jitter=True. Default 0.1 (+/-10%).
    """


    def decorator(func: Callable) -> Callable:
        _backend = backend if backend is not None else MemoryBackend()
        _group = SingleFlightGroup()

        def default_key_fn(*args: Any, **kwargs: Any) -> str:
            raw = f"{func.__module__}.{func.__qualname__}:{args!r}:{sorted(kwargs.items())!r}"
            return hashlib.sha256(raw.encode()).hexdigest()

        _key_fn = key_fn if key_fn is not None else default_key_fn

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            key = _key_fn(*args, **kwargs)

            cached_val = _backend.get(key)
            if cached_val is not None:
                return cached_val

            def compute() -> Any:
                # Double-checked: another thread may have already
                # populated the cache while we were waiting to become
                # the leader in _group.execute().
                val = _backend.get(key)
                if val is not None:
                    return val
                result = func(*args, **kwargs)
                effective_ttl = apply_jitter(ttl, jitter_spread) if jitter else ttl
                _backend.set(key, result, effective_ttl)
                return result

            return _group.execute(key, compute)

        # Exposed for testing/introspection, not part of the stable API yet.
        wrapper.cache_backend = _backend
        wrapper.cache_group = _group

        return wrapper
    return decorator