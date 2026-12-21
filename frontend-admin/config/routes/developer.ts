import { pageRoute } from './helpers';

export default [
  { path: '/developer', redirect: '/developer/resources' },
  pageRoute('/developer/resources'),
  pageRoute('/developer/policies'),
];
