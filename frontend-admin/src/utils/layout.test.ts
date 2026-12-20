import { describe, expect, it } from 'vitest';
import { menuTrail } from './layout';

describe('面包屑菜单层级', () => {
  const menus = [
    {
      path: '/admin',
      name: '系统管理',
      children: [{ path: '/admin/accounts', name: '管理员账号' }],
    },
    {
      path: '/admin/logs',
      name: '审计日志',
      children: [
        { path: '/admin/logs/login', name: '登录日志' },
        { path: '/admin/logs/operation', name: '操作日志' },
      ],
    },
  ];

  it.each([
    ['/admin/logs/login', '审计日志', '登录日志'],
    ['/admin/logs/operation', '审计日志', '操作日志'],
    ['/admin/accounts', '系统管理', '管理员账号'],
  ])('根据菜单父级匹配 %s', (path, parent, page) => {
    expect(menuTrail(menus, path)?.map((menu) => menu.name)).toEqual([
      parent,
      page,
    ]);
  });

  it('未匹配的页面保留默认处理', () => {
    expect(menuTrail(menus, '/admin/unknown')).toBeUndefined();
  });
});
