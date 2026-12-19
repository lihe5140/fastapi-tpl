---
name: casbin-permission-change
description: Change Casbin authorization, role membership, API grants, menu grants, or policy invalidation in the FastAPI backend and admin UI.
---

# Casbin permission changes

Apply this skill whenever a change affects `casbin_rule`, administrator role bindings, API authorization, menu visibility, or the frontend role authorization editor.

## Policy model in this repository

- `g` rules bind administrator IDs to role codes: `g, admin_id, role_code`.
- API `p` rules use role code, API path, and uppercase HTTP method: `p, role_code, path, METHOD`. A permission is the method and path pair.
- Menu `p` rules use role code, encoded menu path from `menu_policy_path(code)`, and action `MENU`.
- The authorization matcher checks the HTTP operation, including the method. Do not collapse a path into a method-agnostic grant.
- `casbin_rule` is the source of truth. Do not reintroduce or write to legacy permission join tables.

## Safe change procedure

1. Read `admin_policy/model.conf`, `resources.py`, dependencies, manager, role router, and relevant frontend authorization code.
2. Validate API grants against the registered `PERMISSION_RESOURCES`; normalize methods to uppercase and keep path matching semantics intact.
3. Keep menu grants separate from API grants. Use menu codes at the API boundary and the shared encoding helper for stored policies.
4. On policy writes, update the policy revision transactionally, reload the local Casbin enforcer, and publish the Redis invalidation message. Preserve existing audit logging.
5. Preserve `super_admin` protections: its built-in API and menu policy cannot be replaced, and at least one active super administrator must remain.
6. Update both the backend and role authorization UI when payload semantics change.

## Verification

Check at least one permitted and one denied HTTP method for an API path, plus menu visibility and role-membership behavior. Include regression coverage for revision reload and built-in role safeguards where practical.
