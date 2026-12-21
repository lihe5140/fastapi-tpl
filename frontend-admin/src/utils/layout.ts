import type { MenuDataItem, ProLayoutProps } from '@ant-design/pro-components';

export function usesBreadcrumbActions(settings?: Partial<ProLayoutProps>) {
  return (
    settings?.layout === 'side' &&
    (settings.siderMenuType ?? settings.menu?.type ?? 'sub') === 'sub'
  );
}

export function isLayoutLocaleEnabled(settings: unknown) {
  return (settings as { locale?: boolean } | undefined)?.locale !== false;
}

// 面包屑沿菜单树查找实际父级，允许菜单层级与 URL 深度不同。
export function menuTrail(
  menus: MenuDataItem[],
  pathname: string,
): MenuDataItem[] | undefined {
  for (const menu of menus) {
    if (menu.path === pathname) return [menu];
    const children = menu.children && menuTrail(menu.children, pathname);
    if (children) return [menu, ...children];
  }
  return undefined;
}
