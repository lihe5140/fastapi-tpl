export const homePath = '/dashboard/workplace';

export const dashboardPages = [
  {
    path: homePath,
    name: '工作台',
    icon: 'home',
    component: './dashboard/workplace',
  },
  {
    path: '/dashboard/analysis',
    name: '分析页',
    icon: 'barChart',
    component: './dashboard/analysis',
  },
  {
    path: '/dashboard/monitor',
    name: '监控页',
    icon: 'lineChart',
    component: './dashboard/monitor',
  },
];

export const dashboardRoutes = [
  { path: '/welcome', redirect: homePath },
  { path: '/dashboard', redirect: homePath },
  ...dashboardPages.map((page) => ({ ...page, access: 'canAdmin' })),
];
