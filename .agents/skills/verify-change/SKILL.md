---
name: verify-change
description: Choose and run focused backend, frontend, migration, or CI verification commands for changes in this FastAPI and Ant Design Pro repository.
---

# Verify repository changes

Apply this skill after implementing a change when the user asks for tests, verification, CI fixes, or when validation is necessary to complete the requested work.

## Backend checks

Run from `backend/` with the project environment prepared by `./run.sh sync`. Supply development tools through uv without changing the runtime dependency pins.

```bash
uv run --no-sync --with ruff ruff check app migrations
uv run --no-sync --with mypy mypy app
```

- Target zero Ruff and MyPy errors. Resolve dependency defaults with the [shared aliases and Annotated](../fastapi-module/SKILL.md#route-dependencies). Preserve the existing lint rules.
- For dependency refactors, compare `app.openapi()` and `app.state.permission_resources` from `app.main` before and after. Exercise the affected admin or user endpoints with valid and missing credentials. Check rejection of insufficient grants for protected APIs.
- For installation, migration or permission integration tests, run `bash scripts/check_install.sh` from the repository root with an explicit test `APP_ENV_FILE`, an empty disposable MySQL database named by `DATABASE_NAME` starting with `tpl_check_`, and a test Redis instance. The script writes test data and runs resource sync and release smoke checks. Verify migration rollback separately in a disposable database when relevant.

## Other verification commands

- Frontend type check: from `frontend-admin/`, run `pnpm run tsc`.
- Frontend lint: from `frontend-admin/`, run `pnpm run biome:lint`.
- Frontend tests and production build: run `pnpm run test` and `pnpm run build`.
- Version consistency: from repository root, run `python3 scripts/check_versions.py`.
- Database migration verification needs local MySQL and Redis. Use the development environment and `backend/run.sh`; never reset a non-development database.

## Reporting

Run the checks relevant to changed code rather than claiming a broad verification from one passing command. State exact commands and results. Distinguish failing checks from checks that could not start because a dependency or service is missing, and include the first actionable error.

## Architecture checks

Run `uv run --no-sync python -m unittest discover -s tests` in backend. The install job runs these checks too. On a configured installation use `./run.sh check-resources` for a read-only comparison. For a pure refactor freeze the original contract with `uv run --no-sync python -m scripts.check_contract --freeze /path/to/new.json` and use `--compare` on the same unchanged database after each module move. Keep snapshots outside the repository.
