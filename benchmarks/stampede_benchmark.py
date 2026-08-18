"""Benchmark: proves flightlock's stampede protection under real concurrent
load, by comparing origin-call counts and total wall-clock time with and
without flightlock.

Run with:
    python benchmarks/stampede_benchmark.py
"""

from __future__ import annotations

import threading 
import time

from flightlock import cached

NUM_CONCURRENT_REQUESTS = 200
SIMULATED_ORIGIN_LATENCY = 0.3  # seconds -- e.g. a slow DB query

def run_naive(origin_call_count: list[int]) -> float:
    """Simulates what happens with NO stampede protection: every
    concurrent caller independently hits the origin.
    """

    def naive_origin_call():
        origin_call_count[0] += 1
        time.sleep(SIMULATED_ORIGIN_LATENCY)
        return "value"

    start = time.monotonic()
    threads = [threading.Thread(target=naive_origin_call) for _ in range(NUM_CONCURRENT_REQUESTS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.monotonic() - start

def run_flightlock(origin_call_count: list[int]) -> float:
    """Same scenario, protected by flightlock's @cached() decorator."""

    @cached(ttl=60)
    def protected_origin_call():
        origin_call_count[0] += 1
        time.sleep(SIMULATED_ORIGIN_LATENCY)
        return "value"

    start = time.monotonic()
    threads = [threading.Thread(target=protected_origin_call) for _ in range(NUM_CONCURRENT_REQUESTS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.monotonic() - start

def main() -> None:
    print(f"Simulating {NUM_CONCURRENT_REQUESTS} concurrent requests for the same key,")
    print(f"with a {SIMULATED_ORIGIN_LATENCY}s simulated origin latency.\n")

    naive_calls = [0]
    naive_time = run_naive(naive_calls)
    print("WITHOUT flightlock (naive):")
    print(f"  Origin calls:  {naive_calls[0]}")
    print(f"  Wall time:     {naive_time:.3f}s\n")

    flightlock_calls = [0]
    flightlock_time = run_flightlock(flightlock_calls)
    print("WITH flightlock:")
    print(f"  Origin calls:  {flightlock_calls[0]}")
    print(f"  Wall time:     {flightlock_time:.3f}s\n")

    reduction = (1 - flightlock_calls[0] / naive_calls[0]) * 100
    print(f"Result: {reduction:.1f}% fewer origin calls with flightlock")
    print(f"        ({naive_calls[0]} -> {flightlock_calls[0]} calls for {NUM_CONCURRENT_REQUESTS} concurrent requests)")


if __name__ == "__main__":
    main()