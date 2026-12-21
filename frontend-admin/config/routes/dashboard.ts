import { pageRoute } from './helpers';
import { homePath } from './paths';

export const dashboardPages = [
  {
    path: homePath,
    name: '工作台',
    icon: 'home',
  },
  {
    path: '/dashboard/analysis',
    name: '分析页',
    icon: 'barChart',
  },
  {
    path: '/dashboard/monitor',
    name: '监控页',
    icon: 'lineChart',
  },
];

export default [
  { path: '/dashboard', redirect: homePath },
  ...dashboardPages.map(({ path, name, icon }) => ({
    ...pageRoute(path),
    name,
    icon,
  })),
];
