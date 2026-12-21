export function pageRoute(path: string) {
  return { path, component: `.${path}`, access: 'canAdmin' };
}
