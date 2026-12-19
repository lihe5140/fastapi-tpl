---
name: verify-change
description: Choose and run focused backend, frontend, migration, or CI verification commands for changes in this FastAPI and Ant Design Pro repository.
---

# Verify repository changes

Apply this skill after implementing a change when the user asks for tests, verification, CI fixes, or when validation is necessary to complete the requested work.

## Verification commands

- Frontend type check: from `frontend-admin/`, run `ppnpm run tsc`.
- Frontend lint: from `frontend-admin/`, run `ppnpm run biome:lint`.
- Frontend tests and production build: run `ppnpm run test` and `ppnpm run build`.
- Backend checks: from `backend/`, use `uv run pytest`, `uv run ruff check app migrations`, and `uv run mypy app` when those tools and tests are configured.
- Version consistency: from repository root, run `python3 scripts/check_versions.py`.
- Database migration verification needs local MySQL and Redis. Use the development environment and `backend/run.sh`; never reset a non-development database.

## Reporting

Run the checks relevant to changed code rather than claiming a broad verification from one passing command. State exact commands and results. Distinguish failing checks from checks that could not start because a dependency or service is missing, and include the first actionable error.
