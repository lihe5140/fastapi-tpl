import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Dropdown, Modal, message, Space, Tag, Typography } from 'antd';
import { useRef, useState } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { usePermissions } from '@/hooks/usePermissions';
import { adminRequest, backendError } from '@/services/backend';
import Detail from './components/Detail';
import Editor from './components/Editor';
import {
  endpoint,
  formatTime,
  genders,
  mayCreateUser,
  methods,
  type UserAction,
} from './model';

function range(title: string, field: string): ProColumns<AdminRecord> {
  return {
    title,
    dataIndex: field,
    valueType: 'dateRange',
    hideInTable: true,
    search: {
      transform: ([start, end]) => ({
        [`${field}_start`]: `${start}T00:00:00`,
        [`${field}_end`]: `${end}T23:59:59.999999`,
      }),
    },
  };
}

export default function Users() {
  const action = useRef<ActionType | undefined>(undefined);
  const { can } = usePermissions();
  const [creationEnabled, setCreationEnabled] = useState(false);
  const [drawer, setDrawer] = useState<UserAction>();
  const [detail, setDetail] = useState<number>();
  const [modal, holder] = Modal.useModal();
  const reload = () => action.current?.reload();
  const manage = can('user.account.management');
  const remark = manage && can('user.account.remark');
  function confirm(id: number, operation: 'enable' | 'revoke') {
    const enable = operation === 'enable';
    modal.confirm({
      title: enable ? `启用用户 #${id}？` : `强制用户 #${id} 退出全部设备？`,
      content: enable
        ? '启用后该用户可以重新登录。'
        : '当前会话将全部失效，用户可使用原密码重新登录。',
      okButtonProps: { danger: !enable },
      onOk: async () => {
        try {
          await adminRequest(
            `${endpoint}/${id}${enable ? '/status' : '/sessions'}`,
            enable
              ? { method: 'PATCH', data: { status: 'active' } }
              : { method: 'DELETE' },
          );
          message.success('操作成功');
          reload();
        } catch (e) {
          message.error(backendError(e));
        }
      },
    });
  }
  const columns: ProColumns<AdminRecord>[] = [
    {
      title: '关键词',
      dataIndex: 'keyword',
      order: 2,
      hideInTable: true,
      fieldProps: { placeholder: '用户名、昵称、完整手机号或邮箱' },
    },
    {
      title: '用户 ID',
      dataIndex: 'user_id',
      order: 3,
      hideInTable: true,
      valueType: 'digit',
      fieldProps: { min: 1, precision: 0 },
    },
    {
      title: '登录方式',
      dataIndex: 'identity_type',
      hideInTable: true,
      valueEnum: { mobile: '手机号', email: '邮箱' },
    },
    {
      title: '用户信息',
      dataIndex: 'nickname',
      search: false,
      width: 210,
      render: (_, row) => (
        <Space>
          <AdminAvatar size={36} avatar={String(row.avatar ?? '')} />
          <div style={{ maxWidth: 150 }}>
            <Typography.Text ellipsis style={{ maxWidth: 150 }}>
              {String(row.nickname || '未设置昵称')}
            </Typography.Text>
            <div>
              <Typography.Text type="secondary">ID {row.id}</Typography.Text>
            </div>
          </div>
        </Space>
      ),
    },
    {
      title: '用户名',
      dataIndex: 'username',
      search: false,
      ellipsis: true,
      width: 150,
    },
    { title: '手机号', dataIndex: 'mobile', search: false },
    {
      title: '邮箱',
      dataIndex: 'email',
      search: false,
      ellipsis: true,
      width: 200,
    },
    {
      title: '性别',
      dataIndex: 'gender',
      search: false,
      render: (_, r) => genders[Number(r.gender)] ?? '—',
    },
    {
      title: '登录方式',
      dataIndex: 'identity_types',
      search: false,
      render: (_, r) =>
        (r.identity_types as string[]).map((k) => (
          <Tag key={k}>{methods[k] ?? k}</Tag>
        )),
    },
    {
      title: '状态',
      dataIndex: 'status',
      order: 1,
      valueEnum: {
        active: { text: '启用', status: 'Success' },
        disabled: { text: '停用', status: 'Default' },
      },
    },
    ...(manage
      ? [
          {
            title: '管理备注',
            dataIndex: 'remark',
            width: 190,
            search: false as const,
            ellipsis: true,
          },
        ]
      : []),
    range('注册时间', 'registered'),
    range('最后登录', 'login'),
    {
      title: '注册时间',
      dataIndex: 'registered_at',
      search: false,
      render: (_, r) => formatTime(r.registered_at),
    },
    {
      title: '最后登录时间',
      dataIndex: 'last_login_at',
      search: false,
      render: (_, r) => formatTime(r.last_login_at),
    },
    {
      title: '操作',
      valueType: 'option',
      hideInTable:
        !manage &&
        !['detail', 'status', 'reset', 'revoke'].some((key) =>
          can(`user.account.${key}`),
        ),
      fixed: 'right',
      width: 214,
      render: (_, row) => {
        const id = Number(row.id),
          active = row.status === 'active',
          nickname = String(row.nickname || '未设置昵称');
        const items = [
          {
            key: 'revoke',
            label: '强制退出登录',
            onClick: () => confirm(id, 'revoke'),
          },
          {
            key: 'reset',
            label: '重置密码',
            onClick: () =>
              modal.confirm({
                title: `确认重置用户 #${id} 的密码？`,
                content: '设置临时密码后，原密码和所有登录会话将失效。',
                okText: '继续',
                okButtonProps: { danger: true },
                onOk: () => setDrawer({ kind: 'reset', id, nickname }),
              }),
          },
        ].filter((item) => can(`user.account.${item.key}`));
        return [
          (manage || can('user.account.detail')) && (
            <a key="detail" onClick={() => setDetail(id)}>
              详情
            </a>
          ),
          remark && (
            <a
              key="remark"
              onClick={() => setDrawer({ kind: 'remark', id, nickname })}
            >
              备注
            </a>
          ),
          can('user.account.status') && (
            <a
              key="status"
              onClick={() =>
                active
                  ? setDrawer({ kind: 'disable', id, nickname })
                  : confirm(id, 'enable')
              }
            >
              {active ? '停用' : '启用'}
            </a>
          ),
          items.length > 0 && (
            <Dropdown key="more" trigger={['click']} menu={{ items }}>
              <a>更多</a>
            </Dropdown>
          ),
        ];
      },
    },
  ];
  return (
    <AdminTable
      endpoint={endpoint}
      paginated
      actionRef={action}
      columns={columns}
      headerTitle="用户管理"
      columnsState={{ defaultValue: { gender: { show: false } } }}
      onRecordsLoaded={(_, page) =>
        setCreationEnabled(
          !!page &&
            'admin_creation_enabled' in page &&
            page.admin_creation_enabled === true,
        )
      }
      filters={[
        'user_id',
        'keyword',
        'identity_type',
        'status',
        'registered_start',
        'registered_end',
        'login_start',
        'login_end',
      ]}
      toolBarRender={() =>
        mayCreateUser(creationEnabled, can)
          ? [
              <Button
                key="create"
                type="primary"
                onClick={() => setDrawer({ kind: 'create' })}
              >
                新增用户
              </Button>,
            ]
          : []
      }
    >
      {holder}
      {drawer && (
        <Editor
          action={drawer}
          close={() => setDrawer(undefined)}
          reload={reload}
        />
      )}
      {detail && <Detail id={detail} close={() => setDetail(undefined)} />}
    </AdminTable>
  );
}
