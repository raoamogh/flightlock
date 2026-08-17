"""Tests for TTL jitter."""

from __future__ import annotations

import pytest

from flightlock.jitter import apply_jitter


def test_jitter_stays_within_spread_bounds():
    ttl = 60
    spread = 0.1
    for _ in range(1000):
        result = apply_jitter(ttl, spread=spread)
        assert 54 <= result <= 66


def test_jitter_produces_varied_values():
    """Sanity check that jitter is actually randomizing, not just
    returning the same value every time.
    """
    results = {apply_jitter(60, spread=0.1) for _ in range(50)}
    assert len(results) > 40  # allow for some extremely unlikely collisions


def test_zero_spread_returns_exact_ttl():
    assert apply_jitter(60, spread=0) == 60


def test_negative_ttl_raises():
    with pytest.raises(ValueError, match="non-negative"):
        apply_jitter(-5)


def test_spread_out_of_range_raises():
    with pytest.raises(ValueError, match="spread"):
        apply_jitter(60, spread=1.5)
    with pytest.raises(ValueError, match="spread"):
        apply_jitter(60, spread=-0.1)


def test_zero_ttl_returns_zero():
    assert apply_jitter(0, spread=0.1) == 0