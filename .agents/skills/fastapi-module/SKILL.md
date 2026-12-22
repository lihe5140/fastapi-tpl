---
name: fastapi-module
description: Build or change backend features in this repository's FastAPI application, including dependency injection, models, schemas, routers, services, database migrations, and API documentation.
---

# FastAPI module work

Apply this skill when adding or changing backend behavior under `backend/`.

## Repository constraints

- This is a single-company application with no tenant scoping. Department membership belongs to administrators and does not imply data access.
- MySQL and Redis are local infrastructure. Redis is required for caching, policy notifications, and runtime services.
- Use Python 3.12 and `uv`. Install dependencies with `uv pip`; run app commands through `backend/run.sh` or `uv run`.
- Follow existing async FastAPI, SQLAlchemy 2 async session, Pydantic v2, and module boundaries. Keep FastAPI injection at the HTTP boundary. Pass the resolved session and actors into services as ordinary typed arguments.

## Client user boundaries

Keep profile writes in the authenticated client API. Check both `user.admin_creation_enabled` and `user.account.create` for administrator provisioning. Never expose internal remarks or suspension details to clients. Verify both independent registration settings, role grants, audit redaction and session revocation in [client management](../../../docs/client_users.md).

## OpenAPI groups

Reuse ApiTag constants from app/api/tags.py when mounting routers in app/api/v1. For example, use `router.include_router(asset_router, tags=[ApiTag.ASSET])`. Keep business modules independent of app.api. Register new names and Chinese descriptions in OPENAPI_TAGS in display order. Remove unused entries and constants together. Run tests.test_architecture and review the OpenAPI diff before refreshing the baseline.

## Route dependencies

Use the existing `Annotated` aliases in route and dependency signatures. Place required injected parameters before defaulted query parameters. Keep `Depends(...)` inside `Annotated` to avoid Ruff B008.

| Parameter | Import from | Use |
| --- | --- | --- |
| `session: DBSession` | `app.database.dependencies` | Request-scoped SQLAlchemy session |
| `admin: CurrentAdmin` | `app.modules.admin.system.auth.dependencies` | Administrator identity for authenticated operations such as changing one's own password |
| `user: CurrentUser` | `app.modules.app.auth.dependencies` | Authenticated application user |

For a grantable administrator API, declare the permission directly on the handler. `CurrentAdmin` alone only establishes identity. The permission dependency already returns the authenticated `AdminAccount`. Follow `app/modules/admin/assets/router.py` for the full implementation.

```python
from typing import Annotated

from fastapi import Depends

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.dependencies import require_admin_permission


async def list_orders(
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("orders.list", "订单管理"))],
    page: int = 1,
):
    ...
```

## Implementation sequence

1. Inspect the neighboring module's model, schema, router, service, tests, and registered permission resources before choosing the change point.
2. Keep request and response schemas explicit. Write Chinese field descriptions and Chinese OpenAPI summaries/descriptions.
3. For new or changed persistent fields, add SQLAlchemy `comment` text and an Alembic migration. Do not rely on `create_all` for deployed schema upgrades.
4. Register the router in `app/api/v1/admin.py` or `app/api/v1/app.py`. The v1 aggregator already adds the version and client prefix. For each grantable operation, use one HTTP method and a unique, stable permission code. Its first segment identifies the module. Supply a Chinese group and route summary. Route discovery builds the catalog automatically. Map resource codes to business actions in the module’s `permissions.py` and register them in `admin/permissions.py` for the unified role editor. See [Casbin permission changes](../casbin-permission-change/SKILL.md) for synchronization and grant changes.
5. Write the administrator operation audit record in the same transaction as the mutation. Permission or role changes must bump policy revision, reload Casbin, and publish the Redis invalidation notification using the existing helper pattern.
6. Preserve password hashing, refresh-token revocation, soft-delete, and last-super-admin safeguards for account operations.

## Database table names

Use `table_name("order_item")` from `app.database.base` for physical tables, including Alembic operations and foreign key targets such as `table_name("order") + ".id"`. Keep permission codes independent of the prefix. Autogenerate against an unprefixed development database, wrap the generated table references and test both prefix modes. See [deployment](../../../docs/deployment_and_upgrade.md#数据库表前缀).

## Verification

- Use the [backend checks](../verify-change/SKILL.md#backend-checks) for Python changes. For dependency-only refactors, compare OpenAPI and discovered permissions before and after the change.
- For schema changes, inspect the generated Alembic revision and verify upgrade/downgrade SQL. Never run reset against a non-development database.
- Report any skipped database-dependent verification and why it could not run.

## Package ownership

Use the permission prefix under `app/modules/admin/`, e.g. `system.account.list` belongs to `system/account/` and `user.account.list` to `user/account/`. Update the reviewed prefixes in `tests/test_architecture.py` for new domains. Client HTTP handlers belong in `modules/app/`. Put reusable logic in `modules/shared/`; never import either client from shared or cross-import clients. Keep anonymous settings in `api/v1/public.py` backed by the shared public projection. Use `admin/system/log/service.py` for audited administrator operations.

## Standard business modules

Use [the API and business guide](../../../docs/api_and_business.md) and the assets service for new modules. Reuse PageQuery, PageResult, BusinessError and the optional audit and soft-delete mixins. Apply the same visibility predicate to counts, reads and locked mutations. Check related field permissions, validate attachment ownership and commit audit records with the mutation. Verify disabled modules retain registered permission codes.
