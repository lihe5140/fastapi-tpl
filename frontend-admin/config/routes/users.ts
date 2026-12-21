import { pageRoute } from './helpers';

export default [
  { path: '/users', redirect: '/users/accounts' },
  pageRoute('/users/accounts'),
];
