import routes from '@root/config/routes';
import { showDashboardExamples } from '@root/config/routes/dashboard';
import simple from '@root/config/routes.simple';
import { describe, expect, it } from 'vitest';
import {
  catalogPaths,
  pagePaths,
  suggestCode,
} from './pages/system/menus/options';

declare const __PAGE_FILES__: string[];
declare const __MENU_SEED__: {
  code: string;
  path: string;
  menu_type: string;
  parent_code?: string;
}[];

describe('页面、路由与菜单契约', () => {
  it('页面入口与正式 URL 一一对应，辅助组件不生成路由', () => {
    const pages = routes.filter(
      (route) => 'component' in route && route.path !== '/*',
    );
    for (const route of pages)
      expect(route).toMatchObject({ component: `.${route.path}` });
    const entries = __PAGE_FILES__.filter(
      (file) =>
        file.endsWith('/index.tsx') &&
        !file.includes('/components/') &&
        (showDashboardExamples ||
          ![
            'dashboard/analysis/index.tsx',
            'dashboard/monitor/index.tsx',
          ].includes(file)),
    );
    expect(
      pages.map((route) => `${route.path.slice(1)}/index.tsx`).sort(),
    ).toEqual(entries.sort());
  });

  it('每个重定向直接指向有效页面，兜底路由位于最后', () => {
    for (const config of [routes, simple]) {
      expect(config.at(-1)?.path).toBe('/*');
      const paths = config.map((route) => route.path);
      expect(new Set(paths).size).toBe(paths.length);
      const pages = new Set(
        config
          .filter((route) => 'component' in route)
          .map((route) => route.path),
      );
      for (const route of config) {
        if ('redirect' in route)
          expect(pages.has(route.redirect), route.path).toBe(true);
      }
    }
  });

  it('初始内置菜单可选且类型正确，别名和内置公共页面不可重复添加', () => {
    for (const menu of __MENU_SEED__) {
      if (menu.menu_type === 'link') continue;
      expect(menu.code).toBe(suggestCode(menu.path));
      expect(
        menu.menu_type === 'catalog' ? catalogPaths : pagePaths,
        menu.code,
      ).toContain(menu.path);
    }
    for (const path of [...pagePaths, ...catalogPaths]) {
      expect(path).not.toMatch(
        /^\/(admin|auth|user|account|exception|dashboard|welcome)(\/|$)/,
      );
    }
  });

  it('路由生成完整编码，空路径和超长路径留给用户手填', () => {
    expect(suggestCode('/system/accounts')).toBe('system.accounts');
    expect(suggestCode('/logs')).toBe('logs');
    expect(suggestCode()).toBe('');
    expect(suggestCode(`/${'a'.repeat(65)}`)).toBe('');
  });

  it('开发工具是独立顶级目录，子页面使用点分隔编码', () => {
    const tools = __MENU_SEED__.filter((menu) =>
      menu.path?.startsWith('/developer'),
    );
    const root = tools.find((menu) => menu.path === '/developer');
    expect(root?.code).toBe('developer');
    expect(root?.parent_code).toBeUndefined();
    for (const [code, path] of [
      ['developer.resources', '/developer/resources'],
      ['developer.policies', '/developer/policies'],
    ]) {
      expect(tools).toContainEqual(
        expect.objectContaining({
          code,
          path,
          parent_code: 'developer',
        }),
      );
      expect(routes).toContainEqual({ path: `/system${path}`, redirect: path });
    }
  });

  it('普通业务页显式要求管理员身份，登录与强制改密保持独立', () => {
    for (const route of routes) {
      if (!('component' in route)) continue;
      if (route.path === '/auth/password')
        expect(route).not.toHaveProperty('access');
      else if (
        route.path === '/*' ||
        route.path === '/auth/login' ||
        route.path.startsWith('/exception/')
      )
        expect(route).toMatchObject({ layout: false });
      else expect(route).toMatchObject({ access: 'canAdmin' });
    }
  });
});
