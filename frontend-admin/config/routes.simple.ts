export default [
  {
    path: '/account/password',
    component: './auth/password',
  },
  {
    path: '/user',
    layout: false,
    routes: [
      {
        name: '登录',
        path: '/user/login',
        component: './auth/login',
      },
    ],
  },
  {
    path: '/welcome',
    name: '欢迎',
    icon: 'smile',
    component: './dashboard/welcome',
  },
  {
    path: '/admin',
    name: '管理页',
    icon: 'crown',
    access: 'canAdmin',
    routes: [
      {
        path: '/admin',
        redirect: '/admin/accounts',
      },
      {
        path: '/admin/sub-page',
        redirect: '/admin/accounts',
      },
      {
        path: '/admin/accounts',
        name: '管理员账号',
        component: './system/accounts',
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
    component: './exception/404',
    layout: false,
    path: '/*',
  },
];
