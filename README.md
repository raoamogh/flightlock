<p align="center">
  <img src="assets/banner.svg" alt="flightlock banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/raoamogh/flightlock/actions/workflows/ci.yml"><img src="https://github.com/raoamogh/flightlock/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://pypi.org/project/flightlock/"><img src="https://img.shields.io/pypi/v/flightlock.svg" alt="PyPI version"></a>
  <img src="https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue.svg" alt="Python versions">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/code%20style-ruff-black" alt="Code style: ruff">
</p>

<p align="center">
  <img src="https://img.shields.io/github/stars/raoamogh/flightlock?style=social" alt="GitHub stars">
  <img src="https://img.shields.io/github/last-commit/raoamogh/flightlock" alt="Last commit">
  <img src="https://img.shields.io/github/repo-size/raoamogh/flightlock" alt="Repo size">
  <a href="https://github.com/raoamogh/flightlock/issues"><img src="https://img.shields.io/github/issues/raoamogh/flightlock" alt="Open issues"></a>
</p>

## flightlock

Single-flight cache stampede protection for Python.

When a cached value expires under concurrent load, most caching libraries
let every waiting request independently recompute it — hammering your
database or API with N identical calls at once (a "cache stampede" or
"thundering herd"). flightlock ensures only **one** caller recomputes the
value while every other caller waits for and reuses that result.

Named after the "singleflight" pattern used in production caching systems
(e.g. Go's `golang.org/x/sync/singleflight`, `groupcache`).

> **Status:** early alpha (v0.1.0) — core API is still being built. See [Roadmap](#roadmap).

## Table of contents

- [Why](#why)
- [Planned usage](#planned-usage)
- [Features](#features)
- [Installation](#installation)
- [Roadmap](#roadmap)
- [License](#license)

## Why

Picture a cache key with a 60-second TTL that backs an expensive DB query.
The moment it expires, if you get 500 concurrent requests for that key
before it's repopulated, a naive cache sends all 500 straight to your
database at once. flightlock coordinates those 500 callers so exactly one
of them hits the database, and the other 499 wait ~milliseconds for that
one result instead.

## Planned usage

```python
from flightlock import cached

@cached(ttl=60)
def get_user(user_id: int) -> dict:
    return expensive_db_call(user_id)
```

## Features

- [ ] Single-flight stampede protection (in-process)
- [ ] Pluggable backends: in-memory, Redis
- [ ] TTL jitter to prevent synchronized mass-expiry across many keys
- [ ] Metrics hook (hit/miss ratio, latency)
- [ ] Sync and async function support

## Installation

```bash
pip install flightlock          # in-memory backend only
pip install flightlock[redis]   # with Redis backend support
```

*(Not yet published to PyPI — coming once v0.1.0 is feature-complete.)*

## Roadmap

- [x] Project scaffolding, CI, packaging config
- [ ] Core single-flight lock implementation
- [ ] In-memory backend
- [ ] Redis backend
- [ ] TTL jitter
- [ ] Metrics hook
- [ ] Benchmark: stampede protection under concurrent load
- [ ] Full test suite
- [ ] Publish to PyPI

## License

MIT — see [LICENSE](LICENSE).