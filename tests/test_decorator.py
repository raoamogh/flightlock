"""Tests for the @cached() decorator — the public API surface."""

from __future__ import annotations

import threading
import time

from flightlock.backends.memory import MemoryBackend
from flightlock.decorator import cached


def test_basic_caching_returns_correct_value():
    @cached(ttl=60)
    def add(a, b):
        return a + b

    assert add(2, 3) == 5


def test_second_call_uses_cache_not_recompute():
    call_count = 0

    @cached(ttl=60)
    def get_value():
        nonlocal call_count
        call_count += 1
        return "result"

    assert get_value() == "result"
    assert get_value() == "result"
    assert call_count == 1


def test_different_arguments_produce_different_cache_entries():
    @cached(ttl=60)
    def square(n):
        return n * n

    assert square(2) == 4
    assert square(3) == 9


def test_expired_entry_triggers_recompute():
    call_count = 0

    @cached(ttl=0.05)
    def get_value():
        nonlocal call_count
        call_count += 1
        return call_count

    first = get_value()
    time.sleep(0.1)
    second = get_value()

    assert first == 1
    assert second == 2


def test_concurrent_calls_only_compute_once():
    """End-to-end proof: the whole point of the library, through the
    actual public API a user would call.
    """
    call_count = 0
    call_count_lock = threading.Lock()

    @cached(ttl=60)
    def slow_fn():
        nonlocal call_count
        with call_count_lock:
            call_count += 1
        time.sleep(0.2)
        return "computed"

    results = []
    results_lock = threading.Lock()

    def worker():
        result = slow_fn()
        with results_lock:
            results.append(result)

    threads = [threading.Thread(target=worker) for _ in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert call_count == 1
    assert all(r == "computed" for r in results)


def test_custom_backend_is_used():
    backend = MemoryBackend()

    @cached(ttl=60, backend=backend)
    def get_value():
        return "result"

    get_value()
    # The value should now actually be sitting in OUR backend instance,
    # not some hidden default.
    assert backend.exists(get_value.cache_group is not None and list(backend._store.keys())[0])


def test_custom_key_fn_is_used():
    calls = []

    def my_key_fn(*args, **kwargs):
        key = f"custom:{args[0]}"
        calls.append(key)
        return key

    @cached(ttl=60, key_fn=my_key_fn)
    def get_value(n):
        return n * 2

    get_value(5)

    assert "custom:5" in calls


def test_two_decorated_functions_do_not_share_backend():
    @cached(ttl=60)
    def fn_a():
        return "a"

    @cached(ttl=60)
    def fn_b():
        return "b"

    fn_a()
    fn_b()

    assert fn_a.cache_backend is not fn_b.cache_backend

def test_jitter_can_be_disabled_for_exact_ttl():
    """With jitter=False, the TTL used should be exactly what was passed,
    not randomized — useful when a caller wants precise expiry timing.
    """
    from flightlock.backends.memory import MemoryBackend

    backend = MemoryBackend()

    @cached(ttl=10, backend=backend, jitter=False)
    def get_value():
        return "result"

    get_value()
    key = list(backend._store.keys())[0]
    _, expires_at = backend._store[key]

    import time
    remaining = expires_at - time.monotonic()
    # Should be very close to 10s, not jittered
    assert 9.9 <= remaining <= 10.0