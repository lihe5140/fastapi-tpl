const metrics = [
  {
    title: '用户总数',
    path: '/users/accounts',
    permission: 'user.account.list',
    resource: 'users',
  },
  {
    title: '管理员账号',
    path: '/system/accounts',
    permission: 'system.account.list',
    resource: 'accounts',
  },
  {
    title: '角色总数',
    path: '/system/roles',
    permission: 'system.role.list',
    resource: 'roles',
  },
  {
    title: '已登记资产',
    path: '/assets',
    permission: 'assets.list',
    resource: 'assets',
  },
];

export function visibleMetrics(paths: string[], permissions: string[]) {
  return metrics.filter(
    ({ path, permission }) =>
      paths.includes(path) && permissions.includes(permission),
  );
}
