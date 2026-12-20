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
- The backend returns dynamic menu data, while route components are statically registered in `config/routes.ts`. Menu paths must match those route paths.
- Use `src/pages-templete/` as a visual reference when appropriate; implement active pages in the real `src/pages/` tree.
- Keep user-facing page labels, form validation, and operational feedback in Chinese.

## Page implementation

1. Inspect the backend Pydantic schemas and router before implementing a form or operation. Match HTTP methods, payload fields, response shapes, and server-side safeguards.
2. Before using an Ant Design component in new code, run `npx antd info <Component>` and follow the installed version's API.
3. Prefer ProTable's `request` pattern for data lists and expose clear loading, success, validation, and backend-error feedback.
4. Confirm destructive actions. Do not hide backend permission failures or pretend an operation succeeded when the API rejects it.
5. Use one role selector in the account Drawer. Save role metadata and `permissions: [{menu_code, actions}]` together in the role Drawer. Honor disabled actions and their `requires` dependencies. Use effective codes from `/auth/me` for buttons and keep role editing independent of developer tools.

## Verification

Run `pnpm run tsc`, `pnpm run biome:lint`, `pnpm run test`, and `pnpm run build` for relevant frontend changes. If a command cannot run because dependencies or local services are unavailable, report that directly.
