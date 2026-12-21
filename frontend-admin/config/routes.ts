import assets from './routes/assets';
import auth from './routes/auth';
import business from './routes/business';
import dashboard from './routes/dashboard';
import developer from './routes/developer';
import exceptions, { notFound } from './routes/exception';
import files from './routes/files';
import logs from './routes/logs';
import { homePath } from './routes/paths';
import redirects from './routes/redirects';
import settings from './routes/settings';
import system from './routes/system';
import users from './routes/users';

export default [
  ...auth,
  ...dashboard,
  ...system,
  ...developer,
  ...logs,
  ...settings,
  ...files,
  ...users,
  ...assets,
  ...business,
  ...exceptions,
  ...redirects,
  { path: '/', redirect: homePath },
  notFound,
];
