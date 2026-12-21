import { homePath, loginPath, passwordPath, profilePath } from './paths';

const aliases: Record<string, string> = {
  '/welcome': homePath,
  '/user/login': loginPath,
  '/account/profile': profilePath,
  '/account/password': passwordPath,
  '/admin': '/system/accounts',
  '/admin/sub-page': '/system/accounts',
  '/admin/accounts': '/system/accounts',
  '/admin/departments': '/system/departments',
  '/admin/roles': '/system/roles',
  '/admin/menus': '/system/menus',
  '/system/developer': '/developer/resources',
  '/system/developer/resources': '/developer/resources',
  '/system/developer/policies': '/developer/policies',
  '/admin/permissions': '/developer/resources',
  '/admin/policy-resources': '/developer/resources',
  '/admin/policies': '/developer/policies',
  '/admin/logs': '/logs/login',
  '/admin/logs/login': '/logs/login',
  '/admin/logs/operation': '/logs/operation',
};

export function canonicalPath(pathname: string) {
  const path = pathname.replace(/\/$/, '') || '/';
  return aliases[path] ?? path;
}

export default Object.entries(aliases).map(([path, redirect]) => ({
  path,
  redirect,
}));
