"""
The most important test here is test_concurrent_callers_share_one_execution:
it's the actual proof that flightlock does what it claims. Everything else
is supporting correctness (independent keys, exceptions, sequential calls).
"""

from __future__ import annotations

import threading
import time

import pytest

from flightlock.core import SingleFlightGroup


def test_single_caller_gets_correct_value():
    group = SingleFlightGroup()
    result = group.execute("key1", lambda: 42)
    assert result == 42

def test_concurrent_callers_share_one_execution():
    """The core guarantee: N concurrent callers for the SAME key should
    result in exactly 1 execution of the underlying function, with every
    caller receiving that same result.
    """
    group = SingleFlightGroup()
    call_cnt = 0
    call_cnt_lock = threading.Lock()

    def slow_fn():
        nonlocal call_cnt
        with call_cnt_lock:
            call_cnt += 1
        time.sleep(0.2)
        return "computed_value"

    results = []
    results_lock = threading.Lock()

    def worker():
        result = group.execute("shared_key", slow_fn)
        with results_lock:
            results.append(result)

    threads = [threading.Thread(target=worker) for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert call_cnt == 1, (
        f"expected exactly 1 execution, got {call_cnt} — "
        "stampede protection failed"
    )
    assert len(results) == 50
    assert all(r == "computed_value" for r in results)

def test_different_keys_do_not_block_each_other():
    """Callers for DIFFERENT keys must run concurrently, not serialize
    behind each other. This proves the mutex only protects the dict
    bookkeeping, not the function execution itself.
    """
    group = SingleFlightGroup()
    start_times = {}
    start_times_lock = threading.Lock()

    def slow_fn(key):
        with start_times_lock:
            start_times[key] = time.monotonic()
        time.sleep(0.3)
        return key

    threads = [
        threading.Thread(target=lambda k=k: group.execute(k, lambda k=k: slow_fn(k)))
        for k in ["a", "b", "c"]
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # All three should have started within a small window of each other,
    # not staggered by ~0.3s each (which would indicate serialization).
    spread = max(start_times.values()) - min(start_times.values())
    assert spread < 0.1, f"calls appear serialized, start spread was {spread}s"

def test_exception_propagates_to_leader():
    group = SingleFlightGroup()

    def failing_fn():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        group.execute("key1", failing_fn)

def test_exception_propagates_to_all_followers():
    """If the leader's call fails, every waiting follower should also
    receive that same exception, not a silent None or a hang.
    """
    group = SingleFlightGroup()
    errors = []
    errors_lock = threading.Lock()

    def failing_fn():
        time.sleep(0.1)
        raise ValueError("boom")

    def worker():
        try:
            group.execute("shared_key", failing_fn)
        except ValueError as e:
            with errors_lock:
                errors.append(str(e))

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 10
    assert all(e == "boom" for e in errors)

def test_sequential_calls_after_completion_run_independently():
    """After a call for a key completes, the NEXT call for that same key
    should run fresh, not reuse the old (removed) entry.
    """
    group = SingleFlightGroup()
    call_count = 0

    def fn():
        nonlocal call_count
        call_count += 1
        return call_count

    first = group.execute("key1", fn)
    second = group.execute("key1", fn)

    assert first == 1
    assert second == 2
    assert call_count == 2