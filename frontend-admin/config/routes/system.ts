import { pageRoute } from './helpers';

export const accountRoutes = [
  { path: '/system', redirect: '/system/accounts' },
  pageRoute('/system/accounts'),
];

export default [
  ...accountRoutes,
  pageRoute('/system/departments'),
  pageRoute('/system/roles'),
  pageRoute('/system/menus'),
];
