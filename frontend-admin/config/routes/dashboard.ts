import { pageRoute } from './helpers';
import { homePath } from './paths';

// 仅在演示构建中手动开启，菜单和静态路由共用此开关。
export const showDashboardExamples = false;
const pages = [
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

export const dashboardPages = pages.filter(
  (page) => showDashboardExamples || page.path === homePath,
);

export default [
  { path: '/dashboard', redirect: homePath },
  ...dashboardPages.map(({ path, name, icon }) => ({
    ...pageRoute(path),
    name,
    icon,
  })),
];
