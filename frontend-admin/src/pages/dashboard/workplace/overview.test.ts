import { expect, it } from 'vitest';
import { visibleMetrics } from './overview';

it('工作台统计同时要求列表权限与可见菜单', () => {
  const paths = ['/system/roles', '/assets'];
  expect(visibleMetrics(paths, [])).toEqual([]);
  expect(visibleMetrics([], ['system.role.list'])).toEqual([]);
  expect(
    visibleMetrics(paths, ['assets.list', 'user.account.list']).map(
      (item) => item.resource,
    ),
  ).toEqual(['assets']);
});
