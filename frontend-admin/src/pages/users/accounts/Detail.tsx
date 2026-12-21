import { Button, Descriptions, Drawer, message, Table, Tabs } from 'antd';
import { useEffect, useState } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import { backendError, getAdminModuleData } from '@/services/backend';
import { usePermissions } from '../../system/usePermissions';
import { endpoint, formatTime, genders, methods, type User } from './model';

type Identity = {
  identifier: string;
  provider: string;
  identity_type: string;
  created_at: string;
};
type Login = {
  id: number;
  event_type: string;
  login_type: string;
  ip: string;
  status: string;
  created_at: string;
};
const events: Record<string, string> = {
  register: '注册',
  login: '登录',
  logout: '退出',
  refresh: '刷新',
  replay_detected: '重复使用令牌',
};
export default function Detail({
  user,
  close,
}: {
  user: User;
  close: () => void;
}) {
  const { can } = usePermissions();
  const [tab, setTab] = useState('info');
  const [contacts, setContacts] = useState<Pick<User, 'email' | 'mobile'>>();
  const [identities, setIdentities] = useState<Identity[]>([]);
  const [page, setPage] = useState(1);
  const [logs, setLogs] = useState<{ items: Login[]; total: number }>();
  const path = `${endpoint}/${user.id}`;
  useEffect(() => {
    let active = true;
    const fail = (e: unknown) => {
      if (active) message.error(backendError(e));
    };
    if (tab === 'identities')
      getAdminModuleData<Identity[]>(`${path}/identities`)
        .then((rows) => {
          if (active) setIdentities(rows);
        })
        .catch(fail);
    if (tab === 'logs')
      getAdminModuleData<{ items: Login[]; total: number }>(
        `${path}/login-logs`,
        { page, page_size: 10 },
      )
        .then((rows) => {
          if (active) setLogs(rows);
        })
        .catch(fail);
    return () => {
      active = false;
    };
  }, [tab, page, path]);
  const display = contacts ?? user;
  const items = [
    {
      key: 'info',
      label: '基本资料',
      children: (
        <>
          <Descriptions
            column={1}
            size="small"
            bordered
            items={Object.entries({
              头像: <AdminAvatar size={64} avatar={user.avatar} />,
              '用户 ID': user.id,
              昵称: user.nickname,
              手机号: display.mobile,
              邮箱: display.email,
              状态: user.status === 'active' ? '已启用' : '已停用',
              性别: genders[user.gender ?? 0],
              生日: user.birthday,
              个性签名: user.signature,
              注册时间: formatTime(user.registered_at),
              最后登录: formatTime(user.last_login_at),
              密码设置时间: formatTime(user.password_changed_at),
              需修改密码: user.must_change_password ? '是' : '否',
            }).map(([label, value]) => ({
              key: label,
              label,
              children: value || '—',
            }))}
          />
          {can('user.account.view_sensitive') && (
            <Button
              style={{ marginTop: 16 }}
              onClick={async () => {
                if (contacts) {
                  setContacts(undefined);
                  return;
                }
                try {
                  setContacts(
                    await getAdminModuleData<Pick<User, 'email' | 'mobile'>>(
                      `${path}/contacts`,
                    ),
                  );
                } catch (e) {
                  message.error(backendError(e));
                }
              }}
            >
              {contacts ? '隐藏联系方式' : '查看完整联系方式（将记录审计日志）'}
            </Button>
          )}
        </>
      ),
    },
  ];
  if (can('user.account.identities'))
    items.push({
      key: 'identities',
      label: '登录身份',
      children: (
        <Table<Identity>
          rowKey={(r) => r.identity_type + r.identifier + r.created_at}
          dataSource={identities}
          pagination={false}
          columns={[
            {
              title: '方式',
              dataIndex: 'identity_type',
              render: (v) => methods[v] ?? v,
            },
            { title: '标识', dataIndex: 'identifier' },
            {
              title: '来源',
              dataIndex: 'provider',
              render: (v) => (v === 'local' ? '本地' : v),
            },
            { title: '创建时间', dataIndex: 'created_at', render: formatTime },
          ]}
        />
      ),
    });
  if (can('user.account.logs'))
    items.push({
      key: 'logs',
      label: '登录记录',
      children: (
        <Table<Login>
          rowKey="id"
          size="small"
          scroll={{ x: 'max-content' }}
          dataSource={logs?.items}
          pagination={{
            current: page,
            total: logs?.total,
            pageSize: 10,
            onChange: setPage,
            showSizeChanger: false,
          }}
          columns={[
            { title: '时间', dataIndex: 'created_at', render: formatTime },
            {
              title: '事件',
              dataIndex: 'event_type',
              render: (v) => events[v] ?? v,
            },
            {
              title: '方式',
              dataIndex: 'login_type',
              render: (v) => methods[v] ?? v,
            },
            { title: '来源 IP', dataIndex: 'ip' },
            {
              title: '结果',
              dataIndex: 'status',
              render: (v) => (v === 'success' ? '成功' : '失败'),
            },
          ]}
        />
      ),
    });
  return (
    <Drawer open title="用户详情" size="min(660px, 100vw)" onClose={close}>
      <Tabs items={items} activeKey={tab} onChange={setTab} />
    </Drawer>
  );
}
