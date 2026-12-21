import {
  AppstoreOutlined,
  ArrowRightOutlined,
  LockOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { type MenuDataItem, RouteContext } from '@ant-design/pro-components';
import { dashboardPages } from '@root/config/routes/dashboard';
import {
  changePasswordPath,
  homePath,
  profilePath,
} from '@root/config/routes/paths';
import { useQuery } from '@tanstack/react-query';
import { Link, useModel } from '@umijs/max';
import {
  Button,
  Card,
  Col,
  Empty,
  Flex,
  Row,
  Statistic,
  Timeline,
  Typography,
  theme,
} from 'antd';
import dayjs from 'dayjs';
import { useContext } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import AdminPageContainer from '@/components/AdminPageContainer';
import { menuIcons } from '@/components/menuIcons';
import { CardSkeleton } from '@/components/Skeleton';
import { getAdminModuleData } from '@/services/backend';

import { visibleMetrics } from './overview';

function OverviewCard({
  accountId,
  metric,
}: {
  accountId: number;
  metric: ReturnType<typeof visibleMetrics>[number];
}) {
  const { resource, title, path } = metric;
  const stats = useQuery({
    queryKey: ['workplace', accountId, 'total', resource],
    queryFn: () =>
      getAdminModuleData<{ total: number }>(`/api/v1/admin/${resource}`, {
        page: 1,
        page_size: 1,
      }),
    retry: false,
    gcTime: 0,
  });
  return (
    <Card
      size="small"
      title={<Link to={path}>{title}</Link>}
      extra={
        <Link to={path} aria-label={`查看${title}`}>
          <ArrowRightOutlined />
        </Link>
      }
    >
      {stats.isError ? (
        <Button size="small" onClick={() => stats.refetch()}>
          加载失败，重试
        </Button>
      ) : (
        <Statistic loading={stats.isLoading} value={stats.data?.total ?? '—'} />
      )}
    </Card>
  );
}

type Operation = {
  id: number;
  username: string;
  description: string;
  created_at: string;
  result: string;
};
type Entry = Pick<MenuDataItem, 'icon' | 'target'> & {
  name: string;
  path: string;
  group: string;
};

function entries(menus: MenuDataItem[], group = ''): Entry[] {
  return menus.flatMap(({ children, path, name, icon, target, hideInMenu }) => {
    if (!name || hideInMenu || path === '/dashboard') return [];
    if (children?.length) return entries(children, name);
    return path ? [{ path, name, icon, target, group }] : [];
  });
}

function Activities({ accountId }: { accountId: number }) {
  const logs = useQuery({
    queryKey: ['workplace', accountId, 'operations'],
    queryFn: () =>
      getAdminModuleData<{ items: Operation[] }>(
        '/api/v1/admin/logs/operation',
        { page: 1, page_size: 5 },
      ),
    retry: false,
    gcTime: 0,
  });
  return (
    <Card title="最新动态" extra={<Link to="/logs/operation">查看全部</Link>}>
      {logs.isLoading ? (
        <CardSkeleton />
      ) : logs.isError ? (
        <Button onClick={() => logs.refetch()}>加载失败，点击重试</Button>
      ) : logs.data?.items.length ? (
        <Timeline
          items={logs.data.items.map((item) => ({
            key: item.id,
            color: item.result === 'success' ? 'blue' : 'red',
            content: (
              <>
                <strong>{item.username}</strong>　{item.description}
                {item.result === 'failure' ? '（失败）' : ''}
                <div>
                  <Typography.Text type="secondary">
                    {dayjs(item.created_at).format('YYYY-MM-DD HH:mm')}
                  </Typography.Text>
                </div>
              </>
            ),
          }))}
        />
      ) : (
        <Empty description="暂无操作记录" />
      )}
    </Card>
  );
}

export default function Workplace() {
  const { initialState } = useModel('@@initialState');
  const user = initialState?.currentUser;
  const { menuData } = useContext(RouteContext);
  const { token } = theme.useToken();
  const modules = entries(menuData ?? []);
  const profile = useQuery({
    queryKey: ['workplace', user?.id, 'profile'],
    queryFn: () =>
      getAdminModuleData<{
        role_name: string;
        department_path: string | null;
        position: string | null;
      }>('/api/v1/admin/auth/profile'),
    enabled: !!user && !user.must_change_password,
    retry: false,
    gcTime: 0,
  });
  if (!user || user.must_change_password) return null;
  const metrics = visibleMetrics(
    modules.map((item) => item.path),
    user.permissions ?? [],
  );
  const hour = new Date().getHours();
  const greeting =
    hour < 6
      ? '凌晨好'
      : hour < 12
        ? '早上好'
        : hour < 18
          ? '下午好'
          : '晚上好';
  const links = [
    { path: profilePath, name: '个人中心', icon: <UserOutlined /> },
    {
      path: changePasswordPath,
      name: '修改密码',
      icon: <LockOutlined />,
    },
    ...dashboardPages
      .filter((page) => page.path !== homePath)
      .map((page) => ({ ...page, icon: menuIcons[page.icon] })),
  ];
  const colors = [
    token.colorPrimary,
    token.colorSuccess,
    token.colorWarning,
    token.purple,
    token.cyan,
    token.magenta,
  ];
  return (
    <AdminPageContainer title={false}>
      <Flex vertical gap={16}>
        <Card>
          <Flex wrap align="center" justify="space-between" gap={24}>
            <Flex align="center" gap={18} style={{ minWidth: 0 }}>
              <AdminAvatar avatar={user.avatar} size={68} />
              <div style={{ overflowWrap: 'anywhere' }}>
                <Typography.Title level={4} style={{ margin: '0 0 6px' }}>
                  {greeting}，{user.name}
                </Typography.Title>
                <Typography.Text type="secondary">
                  {[
                    profile.data?.role_name,
                    profile.data?.department_path,
                    profile.data?.position,
                  ]
                    .filter(Boolean)
                    .join('　|　') || user.username}
                </Typography.Text>
              </div>
            </Flex>
            <Flex gap={20} wrap>
              <Statistic title="可用菜单" value={modules.length} />
              <Statistic
                title="接口权限"
                value={user.permissions?.length ?? 0}
              />
              <Statistic
                title="最近登录"
                value={
                  user.last_login_at
                    ? dayjs(user.last_login_at).format('MM-DD HH:mm')
                    : '—'
                }
              />
            </Flex>
          </Flex>
        </Card>
        {metrics.length > 0 && (
          <div
            style={{
              display: 'grid',
              gap: 16,
              gridTemplateColumns:
                'repeat(auto-fit,minmax(min(100%, 200px),1fr))',
            }}
          >
            {metrics.map((metric) => (
              <OverviewCard
                key={metric.resource}
                accountId={user.id}
                metric={metric}
              />
            ))}
          </div>
        )}
        <Row gutter={[16, 16]}>
          <Col xs={24} xl={16}>
            <Flex vertical gap={16}>
              <Card title="业务模块" styles={{ body: { padding: 0 } }}>
                {modules.length ? (
                  <Row>
                    {modules.map(
                      ({ name, path, target, icon, group }, index) => {
                        const content = (
                          <Card
                            hoverable
                            variant="borderless"
                            style={{ height: '100%', boxShadow: 'none' }}
                          >
                            <Flex gap={12} align="center">
                              <span
                                style={{
                                  fontSize: 26,
                                  color: colors[index % colors.length],
                                }}
                              >
                                {icon || <AppstoreOutlined />}
                              </span>
                              <Typography.Text strong>{name}</Typography.Text>
                            </Flex>
                            <Flex
                              justify="space-between"
                              style={{ marginTop: 16 }}
                            >
                              <Typography.Text type="secondary">
                                {group || '业务应用'}
                              </Typography.Text>
                              <ArrowRightOutlined
                                style={{ color: token.colorTextQuaternary }}
                              />
                            </Flex>
                          </Card>
                        );
                        return (
                          <Col
                            key={path}
                            xs={24}
                            sm={12}
                            lg={8}
                            style={{
                              borderRight: `1px solid ${token.colorBorderSecondary}`,
                              borderBottom: `1px solid ${token.colorBorderSecondary}`,
                            }}
                          >
                            {target ? (
                              <a href={path} target={target} rel="noreferrer">
                                {content}
                              </a>
                            ) : (
                              <Link to={path}>{content}</Link>
                            )}
                          </Col>
                        );
                      },
                    )}
                  </Row>
                ) : (
                  <Empty
                    style={{ paddingBlock: 24 }}
                    description="暂无已授权的业务菜单"
                  />
                )}
              </Card>
            </Flex>
          </Col>
          <Col xs={24} xl={8}>
            <Flex vertical gap={16}>
              <Card title="便捷导航">
                <Row gutter={[12, 20]}>
                  {links.map(({ path, name, icon }) => (
                    <Col key={path} span={12}>
                      <Link to={path}>
                        {icon}　{name}
                      </Link>
                    </Col>
                  ))}
                </Row>
              </Card>
              {user.permissions?.includes('system.log.operation') &&
                modules.some((item) => item.path === '/logs/operation') && (
                  <Activities accountId={user.id} />
                )}
            </Flex>
          </Col>
        </Row>
      </Flex>
    </AdminPageContainer>
  );
}
