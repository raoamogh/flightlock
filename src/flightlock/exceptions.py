"""Exception types raised by flightlock."""


class FlightlockError(Exception):
    """Base exception for all flightlock errors."""


class BackendError(FlightlockError):
    """Raised when a cache backend fails to read, write, or connect.

    E.g. Redis connection refused, malformed serialized value, etc.
    """


class LockTimeoutError(FlightlockError):
    """Raised when a caller waits too long for another caller's in-flight
    recomputation to finish.

    Not currently used in v0.1 (SingleFlightGroup blocks indefinitely on
    the leader) -- reserved for a future bounded-wait feature.
    """