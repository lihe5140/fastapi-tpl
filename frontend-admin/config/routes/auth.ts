import { pageRoute } from './helpers';
import { loginPath, passwordPath, profilePath } from './paths';

export default [
  { path: loginPath, layout: false, component: './auth/login' },
  { path: passwordPath, component: './auth/password' },
  pageRoute(profilePath),
];
