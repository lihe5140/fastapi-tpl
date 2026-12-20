export default [
  { path: '/account/password', component: './Password' },
  { path: '/assets', component: './Assets', access: 'canAdmin' },
  {
    path: '/user/login',
    layout: false,
    component: './user/login',
  },
  {
    path: '/welcome',
    name: 'welcome',
    component: './Welcome',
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
        component: './Admin',
      },
      {
        path: '/admin/permissions',
        redirect: '/admin/roles',
      },
      {
        path: '/admin/roles',
        component: './Admin',
      },
      {
        path: '/admin/menus',
        component: './Admin',
      },
      {
        path: '/admin/policy-resources',
        component: './Admin',
      },
      {
        path: '/admin/policies',
        component: './Admin',
      },
      {
        path: '/admin/logs',
        redirect: '/admin/logs/login',
      },
      {
        path: '/admin/logs/login',
        component: './Admin',
      },
      {
        path: '/admin/logs/operation',
        component: './Admin',
      },
    ],
  },
  {
    path: '/',
    redirect: '/welcome',
  },
  {
    path: '/*',
    layout: false,
    component: './NotFound',
  },
];
