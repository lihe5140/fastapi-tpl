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

// /admin 前缀由多个顶级目录共用，面包屑应沿菜单树查找实际父级。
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
