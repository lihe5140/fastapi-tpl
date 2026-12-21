---
name: antd-pro-page
description: Implement or revise administrator pages and interactions in the frontend-admin Umi Max, Ant Design Pro, and ProComponents application.
---

# Ant Design Pro page work

Apply this skill when working on active pages, navigation, forms, tables, or frontend API interactions in `frontend-admin/`.

## Repository conventions

- Use Node.js 22+ and pnpm. Keep `package.json` and `pnpm-lock.yaml` synchronized.
- Follow the existing Umi Max, React, TypeScript strict mode, Ant Design 6, and ProComponents patterns.
- Use `src/services/backend.ts` for backend calls. Its request wrapper attaches the access token, refreshes expired access tokens, and redirects on authentication failure.
- Never hand-edit `src/services/ant-design-pro/`; it is generated. Backend APIs in this application are not generated into that directory.
- Keep static routes in `config/routes/<domain>.ts` and aggregate them in `config/routes.ts`. Register enterprise routes in `config/routes/business.ts`. Match `pageRoute('/domain/page')` to `src/pages/domain/page/index.tsx` and the backend menu path. Put supporting components in `components/`. The backend supplies dynamic menu visibility and metadata.
- Use `src/pages-templete/` as a visual reference when appropriate; implement active pages in the real `src/pages/` tree.
- Keep user-facing page labels, form validation, and operational feedback in Chinese.

## Page implementation

1. Inspect the backend Pydantic schemas and router before implementing a form or operation. Match HTTP methods, payload fields, response shapes, and server-side safeguards.
2. Before using an Ant Design component in new code, run `npx antd info <Component>` and follow the installed version's API.
3. Prefer ProTable's `request` pattern for data lists and expose clear loading, success, validation, and backend-error feedback.
4. Confirm destructive actions. Do not hide backend permission failures or pretend an operation succeeded when the API rejects it.
5. Use one role selector in the account Drawer. Save role metadata and `permissions: [{menu_code, actions}]` together in the role Drawer. Honor disabled actions and their `requires` dependencies. Use effective codes from `/auth/me` for buttons and keep role editing independent of developer tools.

## Loading states

- Use the shared placeholders in `src/components/Skeleton` only while initial data is pending. They delay animation by 200 ms. Keep the shell, breadcrumb, toolbar and loaded content visible. Avoid additional timers, duplicate spinners and artificial delays.
- Use `AdminTable` for initial table skeletons and built-in loading on subsequent queries. Keep empty results, failed requests and denied access distinct.
- For asynchronous editors, call `const { editor, open, drawerProps } = useAsyncEditor<Editor>()` at the top of the component and `open(seed, load)` in the event handler. Spread `drawerProps` on `AdminEditorDrawer`. Loaders return complete editor data. The drawer remains dismissible while loading and offers retry on failure. Synchronous forms can render immediately.
- Verify quick and delayed requests, retry, closing and reopening before a previous response, and refresh with existing rows. See [loading conventions](../../../docs/development_standards.md#管理端加载反馈).

## Route changes

- Use `config/routes/paths.ts` for shared authentication and home paths. Keep login, forced password changes, exceptions and redirects explicit. Preserve the final wildcard fallback and reuse shared declarations in the simple layout.
- For a URL move, register old addresses in `config/routes/redirects.ts`, update internal links, menu seed data and an incremental migration for existing installations. Keep menu codes and API permissions stable. Preserve custom paths and avoid taking over occupied destinations.
- Check `src/routes.test.ts`, login redirects with query strings, menu selection, breadcrumbs, direct refresh, and a restricted account. Run the enterprise upgrade drill if the extension registration changes.

## Verification

Run `pnpm run tsc`, `pnpm run biome:lint`, `pnpm run test`, and `pnpm run build` for relevant frontend changes. If a command cannot run because dependencies or local services are unavailable, report that directly.

## Standard business pages

See [the business example](../../../docs/api_and_business.md) and src/pages/assets. Map server sorting with AdminTable sortFields, use the shared drawer and selectors, submit only changed optional fields and handle backendError. Verify read-only, missing field permissions, batch failures and a successful round trip in the browser.

When creating menus, suggest the initial static path as a dot-separated code. Preserve manual edits and existing codes on route changes. External links and groups without a path require manual codes. Check duplicate codes without silently renaming them.
