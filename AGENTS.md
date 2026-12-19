# AGENTS.md

## Project-specific development

Preserve source-backed discovery, local fallback, existing Streamlit UI and FastAPI architecture. Validate authentication and per-user isolation before hosted features; no shared fallback account in hosted mode. Do not expose credentials; use mocked providers for tests. Keep daily generation idempotent and timezone-aware. Use `pytest -q`, additive migrations and disposable test databases.

## Issue-first execution

- Work only in this assigned repository. Inspect relevant code, open issues and PRs, and actual CI; do not scan other repositories or change the scheduled rotation.
- Prioritize failing checks, unfinished eligible PRs and the highest-priority unblocked issue (P0 before P1, P2, P3). Verify the issue against current code and select a narrow, testable vertical slice. Avoid overlapping changes and duplicate issues.
- Scheduled development must produce substantive implementation, bug fixes or regression tests, not merely plans, documentation or status reports. If a PR can safely merge, verify required checks, conflicts and reviews first; after merging, implement the next independent slice in the same repository. If checks are pending, advance another non-overlapping slice when feasible; do not bypass checks or wait idly.
- Preserve existing project identity, features, privacy and saved data. No paid dependencies, destructive operations, secrets or unsupported device/release claims. Run applicable tests and create or update a branch and PR. Verify actual commit and PR links and distinguish local checks from CI or real-device testing.
- Include issue references and acceptance criteria in PRs. Report verified changes, check/merge status and concrete blockers only when execution genuinely cannot advance. Never claim unverified work.

## Starting backlog

- [P0: Require authentication for personal data in hosted deployments](https://github.com/aksharghatole/Daily-Discovery/issues/4)
- [P2: Add a useful weekly learning recap from stored activity](https://github.com/aksharghatole/Daily-Discovery/issues/21)

Use the current issue tracker as the source of truth; these are starting points, not a fixed queue. Add focused follow-ups only when useful.
