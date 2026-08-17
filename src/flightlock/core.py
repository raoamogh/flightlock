"""Core single-flight logic: the stampede protection mechanism.

This is the heart of flightlock. When N concurrent callers request the same
cache key and it's missing or expired, exactly ONE caller (the "leader")
executes the underlying function. Every other caller (a "follower") blocks
and receives the leader's result once it's ready, instead of independently
recomputing.

Pattern: same approach as Go's golang.org/x/sync/singleflight. A dict of
key -> _Call is protected by a single mutex. The leader registers a _Call
before releasing the mutex, runs the wrapped function OUTSIDE the mutex
(so unrelated keys never block each other), then signals an Event that
every waiting follower is blocked on.
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional


class _Call:
    """Represents one in-flight execution of a function for one key.

    Exactly one _Call exists per key at any moment. The leader creates it
    and runs the function; every follower for the same key waits on `done`
    and then reads `value` / `error` off this same object.
    """

    def __init__(self) -> None:
        self.done = threading.Event()
        self.value: Any = None
        self.error: Optional[BaseException] = None


class SingleFlightGroup:
    """Coordinates concurrent access to a single key so only one caller
    executes the underlying function at a time; all other concurrent
    callers for the same key wait for and share that one result.

    One SingleFlightGroup is shared across all callers of a given
    @cached() function.
    """

    def __init__(self) -> None:
        self._mutex = threading.Lock()
        self._calls: dict[str, _Call] = {}

    def execute(self, key: str, fn: Callable[[], Any]) -> Any:
        """Run `fn` for `key`, ensuring only one concurrent caller per key
        actually executes it. Other concurrent callers for the same key
        block until the leader finishes, then receive the same result (or
        the same exception, re-raised in their own thread).
        """
        with self._mutex:
            call = self._calls.get(key)
            if call is not None:
                is_leader = False
            else:
                call = _Call()
                self._calls[key] = call
                is_leader = True

        if not is_leader:
            call.done.wait()
            if call.error is not None:
                raise call.error
            return call.value

        try:
            call.value = fn()
        except BaseException as exc:  # noqa: BLE001 - re-raised to all waiters
            call.error = exc
        finally:
            with self._mutex:
                del self._calls[key]
            call.done.set()

        if call.error is not None:
            raise call.error
        return call.value