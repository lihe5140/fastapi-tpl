import routes from '@root/config/routes';
import { canonicalPath } from '@root/config/routes/redirects';
import type { AdminRecord } from '@/components/AdminTable';

type StaticRoute = {
  path: string;
  component?: string;
  layout?: boolean;
  routes?: StaticRoute[];
};
function visibleRoutes(items: StaticRoute[]): StaticRoute[] {
  return items.flatMap((route) => {
    if (
      route.layout === false ||
      route.path.startsWith('/auth/') ||
      route.path === '/dashboard' ||
      route.path.startsWith('/dashboard/') ||
      canonicalPath(route.path) !== route.path ||
      route.path.includes('*') ||
      route.path.includes(':')
    )
      return [];
    return [route, ...visibleRoutes(route.routes ?? [])];
  });
}
const registered = visibleRoutes(routes);
export const pagePaths = [
  ...new Set(registered.filter((r) => r.component).map((r) => r.path)),
];
export const catalogPaths = [
  ...new Set(
    registered.filter((r) => !r.component && r.path !== '/').map((r) => r.path),
  ),
];

export function parentOptions(
  records: AdminRecord[],
  excluded?: AdminRecord['id'],
): {
  title: string;
  value: number;
  children: ReturnType<typeof parentOptions>;
}[] {
  return records
    .filter((r) => r.id !== excluded && r.menu_type !== 'link')
    .map((r) => ({
      title: String(r.name),
      value: Number(r.id),
      children: parentOptions(r.children ?? [], excluded),
    }));
}
export function suggestCode(
  path: string | undefined,
  fallback: string,
  codes: Set<string>,
) {
  const code = path?.replace(/^\//, '').replaceAll('/', '.').slice(0, 60);
  const base =
    code && /^[A-Za-z][A-Za-z0-9_.:-]*$/.test(code) ? code : fallback;
  let result = base;
  for (let i = 2; codes.has(result); i++) result = `${base}_${i}`;
  return result;
}
