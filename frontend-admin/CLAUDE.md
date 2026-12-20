# Frontend project guidance

This directory contains the Ant Design Pro frontend for the FastAPI administration template. It uses Umi Max, React, TypeScript strict mode, Ant Design 6, and ProComponents 3.

## Package manager and commands

- Node.js 22 or newer and pnpm 10.30.3 or newer. `package.json` enforces these minimums without pinning an exact pnpm release; CI checks the minimum pnpm version.
- Install with `pnpm install --frozen-lockfile` in CI and `pnpm install` locally.
- Run `pnpm start` or `pnpm run dev` to connect to the local FastAPI backend. Run `pnpm run start:mock` to enable mocks. Run `pnpm run tsc` for type checking, `pnpm run biome:lint` for linting, `pnpm run test` for tests, and `pnpm run build` for a production build.
- `pnpm run simple` removes demo pages and dependencies. Review its script before using it and keep work committed so it can be reverted.

## Project conventions

- Never manually edit `src/services/ant-design-pro/`; it is generated. Backend requests belong in `src/services/backend.ts`.
- All protected backend requests must use the shared backend request wrapper so token refresh and unauthorized redirects work consistently.
- Before using a new Ant Design component, run `pnpm exec antd info <Component>` and check the installed component API.
- Use `src/pages-templete/` as a UI reference when useful. Active pages live under `src/pages/`.
- Keep route declarations static in `config/routes.ts`; the backend returns dynamic menu visibility and menu metadata. Keep menu paths aligned with static route paths.
- User-facing management pages and validation messages should be in Chinese.

## UI verification

For frontend changes, run the relevant commands from the package directory: `pnpm run tsc`, `pnpm run biome:lint`, `pnpm run test`, and `pnpm run build`. Mention checks that were blocked by unavailable dependencies or local services.
