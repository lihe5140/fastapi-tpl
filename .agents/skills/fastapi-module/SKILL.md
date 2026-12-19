---
name: fastapi-module
description: Build or change backend features in this repository's FastAPI application, including models, schemas, routers, services, database migrations, and API documentation.
---

# FastAPI module work

Apply this skill when adding or changing backend behavior under `backend/`.

## Repository constraints

- This is a single-company application with no tenant scoping. `department_id` is reserved; do not add department behavior unless the task asks for it.
- MySQL and Redis are local infrastructure. Redis is required for caching, policy notifications, and runtime services.
- Use Python 3.12 and `uv`. Install dependencies with `uv pip`; run app commands through `backend/run.sh` or `uv run`.
- Follow existing async FastAPI, SQLAlchemy 2 async session, Pydantic v2, and module boundaries. Reuse `get_db`, authentication dependencies, and shared response/error patterns.

## Implementation sequence

1. Inspect the neighboring module's model, schema, router, service, tests, and registered permission resources before choosing the change point.
2. Keep request and response schemas explicit. Write Chinese field descriptions and Chinese OpenAPI summaries/descriptions.
3. For new or changed persistent fields, add SQLAlchemy `comment` text and an Alembic migration. Do not rely on `create_all` for deployed schema upgrades.
4. Protected endpoints must use the repository's authorization dependency and be registered in `admin_policy/resources.py` when they are administrator API resources.
5. Mutating administrator endpoints must write an operation audit record. Permission or role changes must bump policy revision, reload Casbin, and publish the Redis invalidation notification using the existing helper pattern.
6. Preserve password hashing, refresh-token revocation, soft-delete, and last-super-admin safeguards for account operations.

## Verification

- Run targeted backend tests when present, plus `uv run ruff check app migrations` and `uv run mypy app` for Python changes when those tools are installed.
- For schema changes, inspect the generated Alembic revision and verify upgrade/downgrade SQL. Never run reset against a non-development database.
- Report any skipped database-dependent verification and why it could not run.
