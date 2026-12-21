---
name: release-upgrade
description: Plan or implement a FastAPI template release, dependency or upstream Ant Design Pro upgrade, database migration, changelog, or downstream upgrade path.
---

# Release and upgrade work

Apply this skill when preparing a template version, upgrading dependencies or the upstream Ant Design Pro base, or changing how an installed project receives updates.

## Version model

- The template release version is shared by root `VERSION`, `backend/pyproject.toml`, and `frontend-admin/package.json`.
- The frontend package manager is pnpm; update `pnpm-lock.yaml` whenever package metadata or dependencies change.
- Dependency lock data such as `backend/requirements.txt` records resolved dependencies, not the template release number.
- Keep the upstream Ant Design Pro base version distinct from the FastAPI template version and document any compatibility boundary.

## Upgrade safety

1. Inspect the current release metadata, changelog, migration history, and upstream version before changing files.
2. Make upgrade steps repeatable and safe for projects that have added business modules. Clearly identify template-owned files and extension points.
3. For database changes, provide forward Alembic migrations. Prefer expand-and-contract changes when deployed data may exist; do not make routine upgrades depend on dropping tables or reseeding.
4. Document required backups, configuration changes, dependency installation commands, migration commands, and rollback limits.
5. Update the shared version consistently and run the version checker plus relevant backend/frontend checks.

## Backend compatibility

Review `docs/backend_module_refactor.md` and run `./run.sh check-resources` before permission synchronization. Keep deployed permission codes, HTTP paths, generated OpenAPI component names and role grants stable across package-only moves. For intentionally changed APIs document the migration, grant impact and rollback in the release notes.
