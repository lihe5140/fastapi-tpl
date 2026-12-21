export default [
  { path: '/account/profile', component: './auth/profile', access: 'canAdmin' },
  { path: '/account/password', component: './auth/password' },
  { path: '/users', redirect: '/users/accounts' },
  {
    path: '/users/accounts',
    component: './users/accounts',
    access: 'canAdmin',
  },
  { path: '/files', redirect: '/files/list' },
  { path: '/files/list', component: './files/list', access: 'canAdmin' },
  { path: '/files/recycle', component: './files/recycle', access: 'canAdmin' },
  { path: '/settings', redirect: '/settings/parameters' },
  {
    path: '/settings/dictionaries',
    component: './settings/dictionaries',
    access: 'canAdmin',
  },
  {
    path: '/settings/parameters',
    component: './settings/parameters',
    access: 'canAdmin',
  },
  { path: '/assets', component: './assets', access: 'canAdmin' },
  {
    path: '/user/login',
    layout: false,
    component: './auth/login',
  },
  {
    path: '/welcome',
    name: 'welcome',
    component: './dashboard/welcome',
  },
  {
    path: '/admin',
    name: 'admin',
    access: 'canAdmin',
    routes: [
      {
        path: '/admin',
        redirect: '/admin/accounts',
      },
      {
        path: '/admin/accounts',
        component: './system/accounts',
      },
      {
        path: '/admin/departments',
        component: './system/departments',
      },
      {
        path: '/admin/permissions',
        redirect: '/admin/roles',
      },
      {
        path: '/admin/roles',
        component: './system/permissions/roles',
      },
      {
        path: '/admin/menus',
        component: './system/menus',
      },
      {
        path: '/admin/policy-resources',
        component: './system/permissions/resources',
      },
      {
        path: '/admin/policies',
        component: './system/permissions/policies',
      },
      {
        path: '/admin/logs',
        redirect: '/admin/logs/login',
      },
      {
        path: '/admin/logs/login',
        component: './system/logs/login',
      },
      {
        path: '/admin/logs/operation',
        component: './system/logs/operation',
      },
    ],
  },
  { path: '/exception/403', layout: false, component: './exception/403' },
  { path: '/exception/404', layout: false, component: './exception/404' },
  { path: '/exception/500', layout: false, component: './exception/500' },
  {
    path: '/',
    redirect: '/welcome',
  },
  {
    path: '/*',
    layout: false,
    component: './exception/404',
  },
];
