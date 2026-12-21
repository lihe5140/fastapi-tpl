import { pageRoute } from './helpers';

export default [
  { path: '/logs', redirect: '/logs/login' },
  pageRoute('/logs/login'),
  pageRoute('/logs/operation'),
];
