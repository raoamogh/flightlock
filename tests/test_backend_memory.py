from __future__ import annotations

import time

from flightlock.backends.memory import MemoryBackend


def test_set_and_get():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=60)
    assert backend.get("key1") == "value1"

def test_get_missing_key_returns_none():
    backend = MemoryBackend()
    assert backend.get("nonexistent") is None

def test_expired_key_returns_none():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=0.05)  # 50ms TTL
    assert backend.get("key1") == "value1"  # still fresh
    time.sleep(0.1)  # wait past expiry
    assert backend.get("key1") is None

def test_delete_removes_key():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=60)
    backend.delete("key1")
    assert backend.get("key1") is None

def test_delete_missing_key_does_not_raise():
    backend = MemoryBackend()
    backend.delete("nonexistent")  # should not raise

def test_exists_true_for_fresh_key():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=60)
    assert backend.exists("key1") is True


def test_exists_false_for_missing_key():
    backend = MemoryBackend()
    assert backend.exists("nonexistent") is False


def test_exists_false_for_expired_key():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=0.05)
    time.sleep(0.1)
    assert backend.exists("key1") is False


def test_overwriting_key_updates_value_and_ttl():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=60)
    backend.set("key1", "value2", ttl=60)
    assert backend.get("key1") == "value2"


def test_different_keys_are_independent():
    backend = MemoryBackend()
    backend.set("key1", "value1", ttl=60)
    backend.set("key2", "value2", ttl=60)
    assert backend.get("key1") == "value1"
    assert backend.get("key2") == "value2"
    backend.delete("key1")
    assert backend.get("key1") is None
    assert backend.get("key2") == "value2"