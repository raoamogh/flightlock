# AI-Assisted Development Policy

## Disclosure

Portions of flightlock — scaffolding, boilerplate, initial drafts of some modules, and code review during development — were produced with AI pair-programming assistance (Claude, by Anthropic). This document explains how, and what that does and doesn't mean about the project.

## What AI assistance was used for

- **Scaffolding**: initial project structure, `pyproject.toml`, CI configuration, packaging boilerplate.
- **First-draft implementations**: initial versions of some modules (e.g. the single-flight lock, backend interfaces) were drafted with AI assistance based on a specified design (e.g. "implement the singleflight pattern using a per-key lock registry").
- **Test generation**: initial test cases were AI-assisted, then reviewed and run against real behavior (including a real local Redis instance for `RedisBackend` tests, and real concurrent-thread tests for the stampede-protection logic — not mocked).
- **Documentation**: README structure, docstrings, and this policy file.
- **Debugging**: AI assistance was used to diagnose test failures during development (see project commit history for real examples — several genuine bugs were caught this way, including a variable-shadowing bug in the decorator and a missing return statement).

## What was NOT delegated

- **Understanding**: every design decision in this codebase — the single-flight pattern, the double-checked locking in `compute()`, the choice of `time.monotonic()` over `time.time()`, the pickle-in-Redis trade-off documented in [SECURITY.md](SECURITY.md) — is understood by the maintainer, not just pasted in. Ask about any of it.
- **Verification**: every test in this repo actually runs and passes locally and in CI (see the [CI badge](https://github.com/raoamogh/flightlock/actions)) — not just written, but genuinely executed against real behavior, including real concurrent threads and a real Redis instance.
- **Final decisions**: architecture choices (pluggable `Backend` interface, per-function `SingleFlightGroup` instances, optional dependency groups for Redis/metrics) were made deliberately, with reasoning the maintainer can explain.

## Why this disclosure exists

Transparency about tooling is becoming a standard expectation in software development, not an admission of weakness. This project would rather be upfront about its process than have that discovered and questioned later. The measure of this codebase is whether it works, is tested, and is understood by its author — not how every line of it first got typed.

## Questions

If you have questions about which parts of the codebase were AI-assisted, or want to verify the maintainer's understanding of any specific piece, open an issue or see [SUPPORT.md](SUPPORT.md).

## Guidance for contributors using AI tools

Using AI tools to help write a pull request is fine and doesn't need to be disclosed line-by-line — but the same standard applied to the maintainer's own use applies to contributors:

- **You must understand your own PR.** If asked "why did you do it this way" or "what does this do if X happens," you should be able to answer without re-generating the explanation. Reviewers will ask.
- **You must actually run the tests, not just generate them.** A PR with tests that were never executed locally, or that don't actually exercise the claimed behavior, will be asked to be fixed regardless of how they were written.
- **Don't submit AI output you haven't read.** Large, unreviewed AI-generated diffs (e.g. "implement the entire async version") are hard to review fairly and often contain subtle issues the submitter can't speak to. Smaller, understood changes are preferred over large, unverified ones.
- **Be honest if asked.** If a maintainer asks whether AI was used for a specific part of a PR, answer directly — this isn't a gotcha, it just helps focus review where it's actually needed (e.g. verifying logic more carefully vs. trusting boilerplate).
- **You're responsible for correctness either way.** "The AI wrote it" is not a defense for a bug, an insecure pattern (e.g. see the `pickle`/`RedisBackend` note in [SECURITY.md](SECURITY.md)), or a license/copyright issue in submitted code. Review AI output for exactly these things before submitting, the same way you'd review your own code.

This isn't a ban — it's the same bar the maintainer holds their own contributions to, described in the section above.

