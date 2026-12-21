import { pageRoute } from './helpers';

export default [
  { path: '/settings', redirect: '/settings/parameters' },
  pageRoute('/settings/parameters'),
  pageRoute('/settings/dictionaries'),
];
