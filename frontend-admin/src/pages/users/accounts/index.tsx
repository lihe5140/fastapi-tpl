import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Dropdown, Modal, message, Tag } from 'antd';
import { useRef, useState } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import Detail from './components/Detail';
import Editor from './components/Editor';
import { endpoint, formatTime, genders, methods, type User } from './model';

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
  const [drawer, setDrawer] = useState<{ user?: User; resetId?: number }>();
  const [detail, setDetail] = useState<User>();
  const [modal, holder] = Modal.useModal();
  const reload = () => action.current?.reload();
  async function show(id: number, edit = false) {
    try {
      const user = await getAdminModuleData<User>(`${endpoint}/${id}`);
      if (edit) setDrawer({ user });
      else setDetail(user);
    } catch (e) {
      message.error(backendError(e));
    }
  }
  function confirm(
    id: number,
    title: string,
    content: string,
    suffix: string,
    status?: string,
  ) {
    modal.confirm({
      title:
        suffix === '/sessions'
          ? `撤销用户 #${id} 的全部会话？`
          : `${title}用户 #${id}？`,
      content,
      okButtonProps: { danger: status !== 'active' },
      onOk: async () => {
        try {
          await adminRequest(
            `${endpoint}/${id}${suffix}`,
            status
              ? { method: 'PATCH', data: { status } }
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
      hideInTable: true,
      fieldProps: { placeholder: '昵称、手机号或邮箱' },
    },
    {
      title: '用户 ID',
      dataIndex: 'user_id',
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
    { title: '用户 ID', dataIndex: 'id', width: 90, search: false },
    {
      title: '头像',
      dataIndex: 'avatar',
      search: false,
      width: 65,
      render: (_, row) => (
        <AdminAvatar size={32} avatar={String(row.avatar ?? '')} />
      ),
    },
    {
      title: '昵称',
      dataIndex: 'nickname',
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
      valueEnum: {
        active: { text: '启用', status: 'Success' },
        disabled: { text: '停用', status: 'Default' },
      },
    },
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
      hideInTable: ![
        'detail',
        'update',
        'status',
        'reset',
        'revoke',
        'delete',
      ].some((key) => can(`user.account.${key}`)),
      fixed: 'right',
      width: 210,
      render: (_, row) => {
        const id = Number(row.id),
          active = row.status === 'active';
        const items = [
          {
            key: 'reset',
            label: '重置密码',
            onClick: () => setDrawer({ resetId: id }),
          },
          {
            key: 'revoke',
            label: '撤销全部会话',
            onClick: () =>
              confirm(
                id,
                '撤销会话',
                '该用户在所有设备上都需重新登录。',
                '/sessions',
              ),
          },
          {
            key: 'delete',
            label: '删除用户',
            danger: true,
            onClick: () =>
              confirm(
                id,
                '删除',
                '账号将无法登录，手机号和邮箱仍保留占用。',
                '',
              ),
          },
        ].filter((item) => can(`user.account.${item.key}`));
        return [
          can('user.account.detail') && (
            <a key="detail" onClick={() => show(id)}>
              详情
            </a>
          ),
          can('user.account.update') && (
            <a key="edit" onClick={() => show(id, true)}>
              编辑
            </a>
          ),
          can('user.account.status') && (
            <a
              key="status"
              onClick={() =>
                confirm(
                  id,
                  active ? '停用' : '启用',
                  active
                    ? '全部会话将失效，重新启用后也需要重新登录。'
                    : '用户可以重新登录。',
                  '/status',
                  active ? 'disabled' : 'active',
                )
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
      headerTitle="客户端用户"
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
        can('user.account.create')
          ? [
              <Button key="create" type="primary" onClick={() => setDrawer({})}>
                新增用户
              </Button>,
            ]
          : []
      }
    >
      {holder}
      {drawer && (
        <Editor
          {...drawer}
          close={() => setDrawer(undefined)}
          reload={reload}
        />
      )}
      {detail && <Detail user={detail} close={() => setDetail(undefined)} />}
    </AdminTable>
  );
}
