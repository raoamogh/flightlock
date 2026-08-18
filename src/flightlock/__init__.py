"""flightlock: single-flight cache stampede protection for Python.

flightlock prevents the "thundering herd" problem: when a cached value
expires under concurrent load, only one caller recomputes it while every
other caller waits for and reuses that result, instead of all of them
hitting the origin (database, API, expensive function) at once.

Named after the "singleflight" pattern used in production caching systems
(e.g. Go's golang.org/x/sync/singleflight, groupcache).

Basic usage:

    from flightlock import cached

    @cached(ttl=60)
    def get_user(user_id: int) -> dict:
        return expensive_db_call(user_id)
"""

from flightlock.decorator import cached
from flightlock.exceptions import BackendError, FlightlockError, LockTimeoutError

__version__ = "0.1.0"

__all__ = [
    "cached",
    "FlightlockError",
    "BackendError",
    "LockTimeoutError",
]