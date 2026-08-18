"""Prometheus-compatible metrics hook for flightlock.

Optional -- requires `pip install flightlock[metrics]`. Tracks cache hits,
misses, errors, and operation latency per decorated function, all labeled
by function name so metrics from different @cached() functions don't mix.

Exposed metrics (standard Prometheus naming conventions):
    flightlock_cache_hits_total{function="..."}      Counter
    flightlock_cache_misses_total{function="..."}    Counter
    flightlock_cache_errors_total{function="..."}    Counter
    flightlock_cache_operation_duration_seconds{function="...", outcome="..."}
        Histogram

A user wires this into their own metrics endpoint via prometheus_client's
standard tools, e.g.:

    from prometheus_client import make_wsgi_app
    # mount make_wsgi_app() at /metrics in their web framework of choice
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager

try:
    from prometheus_client import Counter, Histogram
except ImportError as exc:
    raise ImportError(
        "Metrics support requires the 'prometheus-client' package. "
        "Install it with: pip install flightlock[metrics]"
    ) from exc

CACHE_HITS = Counter(
    "flightlock_cache_hits_total",
    "Total number of cache hits",
    ["function"],
)

CACHE_MISSES = Counter(
    "flightlock_cache_misses_total",
    "Total number of cache misses (value was computed)",
    ["function"],
)

CACHE_ERRORS = Counter(
    "flightlock_cache_errors_total",
    "Total number of errors raised while computing a cached value",
    ["function"],
)

OPERATION_DURATION = Histogram(
    "flightlock_cache_operation_duration_seconds",
    "Time spent per cache operation, from call to return",
    ["function", "outcome"],
)

def record_hit(func_name: str) -> None:
    CACHE_HITS.labels(function=func_name).inc()

def record_miss(func_name: str) -> None:
    CACHE_MISSES.labels(function=func_name).inc()

def record_error(func_name: str) -> None:
    CACHE_ERRORS.labels(function=func_name).inc()


@contextmanager
def time_operation(function_name: str, outcome: str) -> Iterator[None]:
    """Context manager that records the wall-clock duration of the block
    into the operation_duration histogram, labeled by outcome ("hit",
    "miss", or "error").
    """
    start = time.monotonic()
    try:
        yield
    finally:
        elapsed = time.monotonic() - start
        OPERATION_DURATION.labels(function=function_name, outcome=outcome).observe(elapsed)
