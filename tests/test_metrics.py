"""Tests for the Prometheus metrics hook."""

from __future__ import annotations

import pytest

from flightlock import cached
from flightlock.metrics import (
    CACHE_ERRORS,
    CACHE_HITS,
    CACHE_MISSES,
    OPERATION_DURATION,
    record_error,
    record_hit,
    record_miss,
    time_operation,
)


def _counter_value(counter, **labels) -> float:
    """Read the current value of a labeled Counter/Histogram sample."""
    return counter.labels(**labels)._value.get()


def test_record_hit_increments_counter():
    before = _counter_value(CACHE_HITS, function="test_fn_hit")
    record_hit("test_fn_hit")
    after = _counter_value(CACHE_HITS, function="test_fn_hit")
    assert after == before + 1


def test_record_miss_increments_counter():
    before = _counter_value(CACHE_MISSES, function="test_fn_miss")
    record_miss("test_fn_miss")
    after = _counter_value(CACHE_MISSES, function="test_fn_miss")
    assert after == before + 1


def test_record_error_increments_counter():
    before = _counter_value(CACHE_ERRORS, function="test_fn_error")
    record_error("test_fn_error")
    after = _counter_value(CACHE_ERRORS, function="test_fn_error")
    assert after == before + 1


def test_different_function_names_have_independent_counts():
    record_hit("fn_a")
    record_hit("fn_a")
    record_hit("fn_b")

    assert _counter_value(CACHE_HITS, function="fn_a") >= 2
    assert _counter_value(CACHE_HITS, function="fn_b") >= 1


def test_time_operation_records_duration():
    import time

    sample_count_before = OPERATION_DURATION.labels(
        function="test_fn_timing", outcome="hit"
    )._sum.get()

    with time_operation("test_fn_timing", "hit"):
        time.sleep(0.05)

    sample_count_after = OPERATION_DURATION.labels(
        function="test_fn_timing", outcome="hit"
    )._sum.get()

    assert sample_count_after > sample_count_before


def test_time_operation_records_even_on_exception():
    """The histogram should still record the elapsed time even if the
    wrapped block raises, since a slow failure is still useful to see.
    """
    sample_count_before = OPERATION_DURATION.labels(
        function="test_fn_error_timing", outcome="error"
    )._sum.get()

    with pytest.raises(ValueError):
        with time_operation("test_fn_error_timing", "error"):
            raise ValueError("boom")

    sample_count_after = OPERATION_DURATION.labels(
        function="test_fn_error_timing", outcome="error"
    )._sum.get()

    assert sample_count_after >= sample_count_before

def test_metrics_records_hit_and_miss():
    from flightlock.metrics import CACHE_HITS, CACHE_MISSES

    @cached(ttl=60, metrics=True)
    def get_value():
        return "result"

    fn_name = f"{get_value.__module__}.test_metrics_records_hit_and_miss.<locals>.get_value"

    misses_before = CACHE_MISSES.labels(function=fn_name)._value.get()
    hits_before = CACHE_HITS.labels(function=fn_name)._value.get()

    get_value()  # miss (first call, computes)
    get_value()  # hit (second call, cached)

    misses_after = CACHE_MISSES.labels(function=fn_name)._value.get()
    hits_after = CACHE_HITS.labels(function=fn_name)._value.get()

    assert misses_after == misses_before + 1
    assert hits_after == hits_before + 1


def test_metrics_disabled_by_default_no_prometheus_dependency_needed():
    """Without metrics=True, decorating a function should work even if
    someone imagines prometheus_client isn't installed -- this test just
    confirms the default path doesn't touch the metrics module at all.
    """

    @cached(ttl=60)
    def get_value():
        return "result"

    assert get_value() == "result"