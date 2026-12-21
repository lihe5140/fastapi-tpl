---
name: casbin-permission-change
description: Change the administrator API resource catalog, Casbin authorization, role membership, API grants, menu grants, or policy invalidation in the FastAPI backend and admin UI.
---

# Casbin permission changes

Apply this skill whenever a change affects `casbin_rule`, administrator role bindings, API authorization, menu visibility, or the frontend role authorization editor.

## Policy model in this repository

- `g` rules bind administrator IDs to role codes: `g, admin_id, role_code`.
- API `p` rules use role code, API path, and uppercase HTTP method: `p, role_code, path, METHOD`. A permission is the method and path pair.
- Menu `p` rules use role code, encoded menu path from `menu_policy_path(code)`, and action `MENU`.
- The authorization matcher checks the HTTP operation, including the method. Do not collapse a path into a method-agnostic grant.
- `casbin_rule` is the source of truth. Do not reintroduce or write to legacy permission join tables.

## API resource discovery and synchronization

- `backend/app/modules/admin/system/policy/resources.py` discovers direct `Depends(require_admin_permission(code, group))` declarations on registered routes. Follow the [route dependency example](../fastapi-module/SKILL.md#route-dependencies). Preserve stable codes when changing names or groups.
- `admin_api_resources` holds the catalog. `app.state.permission_resources` holds the running service's discovered routes. Keep authorization checks in the Casbin enforcer.
- Development startup defaults to automatic synchronization. Set `PERMISSION_RESOURCE_SYNC_MODE=check` before starting a reloader during route changes. Run `./run.sh check-resources` after each move. Review predicted revocations before any write. Other environments check for drift at startup. During deployment, run `./run.sh sync-resources` from `backend/` after migrations and before starting the new version, using the same `APP_ENV_FILE`.
- Review removed routes and method or path changes before synchronization. Sync retires removed resources and revokes affected ordinary-role grants. Review and explicitly reauthorize changed operations. Do not reuse a historical method and path under another code without a migration.

## Safe change procedure

1. Check `backend/app/permissions/admin_model.conf`, the relevant files under `backend/app/modules/admin/system/policy/`, and the frontend authorization editor when applicable.
2. Validate grants against active catalog rows matching the discovered code, method and path. Uppercase methods and use `keymatch_path()` for FastAPI path parameters before storing or comparing Casbin rules.
3. Bind one role per account through the account endpoints. Preserve bindings on role disable, revoke sessions, and reject deletion while members remain. Validate the target role and actor scope on the server.
   Save menu actions atomically with role metadata. Define module actions in `permissions.py` and aggregate them in `admin/permissions.py`. Resolve `view` and shared dependencies into distinct MENU and method/path policies. Omitting `permissions` preserves existing grants. Check grant authority independently of role editing.
4. On policy writes, bump the revision in the transaction. After commit, reload the local enforcer and publish Redis invalidation using the helpers in `admin/system/policy/changes.py`. Preserve existing audit logging.
5. Preserve `super_admin` protections: its built-in API and menu policy cannot be replaced, and at least one active super administrator must remain.
6. Update both the backend and role authorization UI when payload semantics change.

## Verification

Check at least one permitted and one denied HTTP method for an API path, plus menu visibility and role-membership behavior. Include regression coverage for revision reload and built-in role safeguards where practical.

## Contract checks

Role routes live under `admin/system/role/` and resource discovery under `admin/system/policy/`. Preserve codes, parameter names, verbs and menu grants when moving packages. A check-only run reports potential ordinary-role revocations, reactivations and path collisions. Compare the frozen baseline as well. Never resolve unintended drift by running write sync.

For new built-in menus, derive the stable code from the initial route (/system/accounts → system.accounts). Keep parent_code, action keys and protected catalogs aligned. A later URL change preserves the code. An explicit code migration must check collisions, move exact MENU grants and bump the policy revision.
