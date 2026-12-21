import auth from './routes/auth';
import dashboard from './routes/dashboard';
import exceptions, { notFound } from './routes/exception';
import { homePath } from './routes/paths';
import redirects from './routes/redirects';
import { accountRoutes } from './routes/system';

const pages = [...auth, ...dashboard, ...accountRoutes, ...exceptions];
const paths = new Set(pages.map((page) => page.path));
export default [
  ...pages,
  ...redirects.filter((route) => paths.has(route.redirect)),
  { path: '/', redirect: homePath },
  notFound,
];
