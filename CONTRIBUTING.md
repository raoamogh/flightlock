# Contributing to flightlock

Thanks for considering contributing! This guide covers everything you need to get set up.

## Development setup

```bash
git clone https://github.com/raoamogh/flightlock.git
cd flightlock
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Redis backend tests require a local Redis instance:

```bash
docker run -d --name flightlock-redis -p 6379:6379 redis:7-alpine
```

## Running tests

```bash
pytest
```

Run lint before submitting anything:

```bash
ruff check src tests
```

Both must pass — this is exactly what CI checks on every pull request.

## Making a change

1. Fork the repo and create a branch: `git checkout -b feature/your-feature-name`
2. Write your change, with tests. **PRs without tests for new behavior will not be merged** — see the existing test files (`tests/test_core.py`, `tests/test_decorator.py`, etc.) for the style and rigor expected.
3. Run `ruff check src tests` and `pytest` locally — both must pass.
4. Commit with a clear message (e.g. `feat: add async support to @cached()`).
5. Push and open a pull request describing what changed and why.

## Code style

- Follow the existing patterns: abstract interfaces for anything pluggable (see `backends/base.py`), docstrings explaining *why* a design choice was made, not just *what* the code does.
- Type hints are required on all public functions.
- Keep the core dependency-free — new required dependencies need discussion first; optional features should go behind an extras group (see how `redis` and `metrics` are structured in `pyproject.toml`).

## Reporting bugs

Open a GitHub issue with:
- Python version and OS
- Minimal code to reproduce
- What you expected vs. what happened

## Code of Conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). By participating, you agree to uphold it.