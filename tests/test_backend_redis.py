"""Tests for RedisBackend. Requires a real Redis instance running locally
(see README for Docker setup instructions).
"""

from __future__ import annotations

import time

import pytest

from flightlock.backends.redis import RedisBackend


@pytest.fixture
def backend():
    """A RedisBackend pointed at local Redis, flushed before and after
    each test so tests never interfere with each other's keys.
    """
    b = RedisBackend(host="localhost", port=6379, db=0)
    b._client.flushdb()
    yield b
    b._client.flushdb()


def test_set_and_get(backend):
    backend.set("key1", "value1", ttl=60)
    assert backend.get("key1") == "value1"


def test_get_missing_key_returns_none(backend):
    assert backend.get("nonexistent") is None


def test_expired_key_returns_none(backend):
    backend.set("key1", "value1", ttl=1)  # Redis EX is integer seconds, minimum 1
    assert backend.get("key1") == "value1"
    time.sleep(1.2)
    assert backend.get("key1") is None


def test_delete_removes_key(backend):
    backend.set("key1", "value1", ttl=60)
    backend.delete("key1")
    assert backend.get("key1") is None


def test_delete_missing_key_does_not_raise(backend):
    backend.delete("nonexistent")  # should not raise


def test_exists_true_for_fresh_key(backend):
    backend.set("key1", "value1", ttl=60)
    assert backend.exists("key1") is True


def test_exists_false_for_missing_key(backend):
    assert backend.exists("nonexistent") is False


def test_overwriting_key_updates_value(backend):
    backend.set("key1", "value1", ttl=60)
    backend.set("key1", "value2", ttl=60)
    assert backend.get("key1") == "value2"


def test_different_keys_are_independent(backend):
    backend.set("key1", "value1", ttl=60)
    backend.set("key2", "value2", ttl=60)
    backend.delete("key1")
    assert backend.get("key1") is None
    assert backend.get("key2") == "value2"


def test_complex_object_round_trips_via_pickle(backend):
    """Proves pickle serialization actually works for non-string types,
    not just the simple string cases above.
    """
    value = {"nested": {"list": [1, 2, 3], "tuple": (4, 5)}}
    backend.set("key1", value, ttl=60)
    assert backend.get("key1") == value


def test_connection_error_raises_backend_error():
    """A RedisBackend pointed at a nonexistent server should raise our
    own BackendError, not leak the raw redis.RedisError -- proving the
    exception-wrapping actually works.
    """
    from flightlock.exceptions import BackendError

    bad_backend = RedisBackend(host="localhost", port=9999)  # nothing listening here
    with pytest.raises(BackendError):
        bad_backend.get("key1")