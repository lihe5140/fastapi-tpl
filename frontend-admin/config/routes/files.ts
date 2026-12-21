import { pageRoute } from './helpers';

export default [
  { path: '/files', redirect: '/files/list' },
  pageRoute('/files/list'),
  pageRoute('/files/recycle'),
];
