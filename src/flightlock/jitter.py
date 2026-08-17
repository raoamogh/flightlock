"""TTL jitter: prevents synchronized mass-expiry ("cache avalanche").

If many keys are all cached with the exact same TTL at roughly the same
time (e.g. a cold-start warms 10,000 keys with ttl=60 all at once), they
all expire in the same instant, producing a stampede across many keys
simultaneously rather than just one. Adding a small random offset to each
key's actual expiry spreads that load out over time.
"""

from __future__ import annotations

import random


def apply_jitter(ttl: float, spread: float = 0.1) -> float:
    """Return `ttl` randomly adjusted by up to `spread` fraction in either
    direction.

    E.g. apply_jitter(60, spread=0.1) returns a value uniformly random in
    [54, 66] — 60 seconds +/- 10%.

    Args:
        ttl: the base TTL in seconds.
        spread: fraction of `ttl` to jitter by, in either direction.
            Must be between 0 and 1. Default 0.1 (+/-10%).

    Raises:
        ValueError: if ttl is negative, or spread is not in [0, 1].
    """
    if ttl < 0:
        raise ValueError(f"ttl must be non-negative, got {ttl}")
    if not 0 <= spread <= 1:
        raise ValueError(f"spread must be between 0 and 1, got {spread}")

    offset = ttl * spread
    return random.uniform(ttl - offset, ttl+offset)