# Repository guidance

Use [the development standards](docs/development_standards.md) for module ownership, migration checks, enterprise upgrades and release acceptance. See the root CI workflow for automated checks.

This repository is a single-company FastAPI and Ant Design Pro administration template. It has no tenant model. Administrator department membership is independent of role permissions. MySQL and Redis are local development dependencies; Redis is required by the backend.

## Backend

- Work in `backend/`; use Python 3.12 and `uv` (`uv run`, `uv pip`).
- Follow the existing async FastAPI, SQLAlchemy 2, Pydantic, and module router/service/schema/model patterns.
- Match management packages to stable permission prefixes under `app/modules/admin/`. Register routes in `app/api/v1/admin.py`, `app.py`, or `public.py`. Keep `modules/app` and `modules/admin` independent and reuse `modules/shared` services.
- Register menu actions in `app/modules/admin/permissions.py`. Before reorganizing routes, use `PERMISSION_RESOURCE_SYNC_MODE=check` and compare `./run.sh check-resources` with the original baseline. See [module architecture](docs/backend_module_refactor.md).
- Database schema changes require an Alembic migration. Keep SQLAlchemy column comments and Pydantic field descriptions in Chinese.
- Use `app.database.base.table_name` for business table names and foreign key targets in models and new migrations. Keep `alembic_version` unprefixed. Verify both empty and configured prefixes.
- Add or update registered API permission resources when adding protected endpoints. Mutations must retain operation audit logging and policy revision/reload behavior where applicable.
- Use `backend/run.sh` for local commands. `reset` drops and recreates development data; never target a non-development database.

## Frontend

- Work in `frontend-admin/`; use Node.js 22+ and pnpm 10.30.3 or newer. `package.json` declares minimum versions without pinning an exact pnpm release.
- The admin UI uses Umi Max, Ant Design 6, and ProComponents. API requests go through `src/services/backend.ts` so access-token refresh and redirects stay consistent.
- `src/services/ant-design-pro/` is generated; do not edit it manually. Use `src/pages-templete/` as a visual reference where useful; it is upstream reference material, not the active page implementation.
- Keep static routes in `config/routes/<domain>.ts` and aggregate them in `config/routes.ts`. Register enterprise routes in `config/routes/business.ts`. Match `pageRoute('/domain/page')` to `src/pages/domain/page/index.tsx` and the backend menu path. Put supporting components in `components/`. The backend supplies dynamic menu visibility and metadata.
- Run `pnpm run tsc`, `pnpm run biome:lint`, `pnpm run test`, and `pnpm run build` for frontend verification when relevant.

## Versions and releases

- `VERSION`, `backend/pyproject.toml`, and `frontend-admin/package.json` share the same template version.
- Keep `frontend-admin/pnpm-lock.yaml` in sync with `package.json`. Backend dependency pins in `backend/requirements.txt` are generated from `pyproject.toml` and are not the template release version.
- For schema changes, provide a forward migration and document upgrade/rollback implications. Preserve user-owned README or business changes unless the task explicitly requires changing them.

## Project Skills

Repository Skills live in `.agents/skills/` and are available to Codex when this repository is the workspace:

Invoke one by name in Codex, for example `$fastapi-module` or `$casbin-permission-change`.

- [fastapi-module](.agents/skills/fastapi-module/SKILL.md): backend feature and database changes.
- [antd-pro-page](.agents/skills/antd-pro-page/SKILL.md): frontend pages, navigation, and API interactions.
- [casbin-permission-change](.agents/skills/casbin-permission-change/SKILL.md): roles, Casbin rules, API grants, and menu grants.
- [verify-change](.agents/skills/verify-change/SKILL.md): select and report focused checks.
- [release-upgrade](.agents/skills/release-upgrade/SKILL.md): template versions, dependency upgrades, and downstream migrations.
