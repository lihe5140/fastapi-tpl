import { describe, expect, it } from 'vitest';
import { menuTrail } from './layout';

describe('面包屑菜单层级', () => {
  const menus = [
    {
      path: '/system',
      name: '系统管理',
      children: [{ path: '/system/accounts', name: '管理员账号' }],
    },
    {
      path: '/developer',
      name: '开发工具',
      children: [
        { path: '/developer/resources', name: 'API 权限资源' },
        { path: '/developer/policies', name: 'Casbin 策略' },
      ],
    },
    {
      path: '/logs',
      name: '审计日志',
      children: [
        { path: '/logs/login', name: '登录日志' },
        { path: '/logs/operation', name: '操作日志' },
      ],
    },
  ];

  it.each([
    ['/developer/resources', '开发工具', 'API 权限资源'],
    ['/developer/policies', '开发工具', 'Casbin 策略'],
    ['/logs/login', '审计日志', '登录日志'],
    ['/logs/operation', '审计日志', '操作日志'],
    ['/system/accounts', '系统管理', '管理员账号'],
  ])('根据菜单父级匹配 %s', (path, parent, page) => {
    expect(menuTrail(menus, path)?.map((menu) => menu.name)).toEqual([
      parent,
      page,
    ]);
  });

  it('未匹配的页面保留默认处理', () => {
    expect(menuTrail(menus, '/system/unknown')).toBeUndefined();
  });
});
