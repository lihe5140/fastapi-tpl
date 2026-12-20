import {
  type ActionType,
  DrawerForm,
  ProFormText,
  type ProColumns,
} from '@ant-design/pro-components';
import { Button, Form, Input, message, Popconfirm } from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { adminRequest, backendError } from '@/services/backend';

const endpoint = '/api/v1/admin/accounts';

const columns: ProColumns<AdminRecord>[] = [
  { title: '账号', dataIndex: 'username', copyable: true },
  { title: '邮箱', dataIndex: 'email', search: false },
  { title: '手机号', dataIndex: 'mobile', search: false },
  {
    title: '状态',
    dataIndex: 'status',
    valueEnum: {
      active: { text: '启用', status: 'Success' },
      disabled: { text: '停用', status: 'Default' },
    },
  },
  {
    title: '最后登录时间',
    dataIndex: 'last_login_at',
    valueType: 'dateTime',
    search: false,
  },
  {
    title: '创建时间',
    dataIndex: 'created_at',
    valueType: 'dateTime',
    search: false,
  },
];

export default function AdminAccounts() {
  const actionRef = useRef<ActionType | undefined>(undefined);
  const [editorOpen, setEditorOpen] = useState(false);

  const saveEditor = async (values: Record<string, unknown>) => {
    await adminRequest(endpoint, {
      method: 'POST',
      data: {
        username: values.username,
        password: values.password,
        email: values.email || null,
        mobile: values.mobile || null,
      },
    });
    message.success('管理员账号已创建。');
    void actionRef.current?.reload();
  };

  const updateStatus = async (record: AdminRecord) => {
    const id = record.id;
    if (id === undefined) return;
    const nextStatus = record.status === 'active' ? 'disabled' : 'active';
    try {
      await adminRequest(`${endpoint}/${id}/status`, {
        method: 'PATCH',
        data: { status: nextStatus },
      });
      message.success(nextStatus === 'active' ? '已启用。' : '已停用。');
      void actionRef.current?.reload();
    } catch (error) {
      message.error(backendError(error));
    }
  };

  const deleteRecord = async (record: AdminRecord) => {
    if (record.id === undefined) return;
    try {
      await adminRequest(`${endpoint}/${record.id}`, { method: 'DELETE' });
      message.success('已删除。');
      void actionRef.current?.reload();
    } catch (error) {
      message.error(backendError(error));
    }
  };

  const actionColumn: ProColumns<AdminRecord> = {
    title: '操作',
    valueType: 'option',
    fixed: 'right',
    render: (_, record) => {
      return [
        <Popconfirm
          key="sessions"
          title={`撤销 ${String(record.username)} 在所有设备上的会话？`}
          onConfirm={async () => {
            try {
              await adminRequest(`${endpoint}/${record.id}/sessions`, {
                method: 'DELETE',
              });
              message.success('会话已撤销');
            } catch (error) {
              message.error(backendError(error));
            }
          }}
        >
          <Button type="link" size="small">
            撤销会话
          </Button>
        </Popconfirm>,
        <DrawerForm<{ new_password: string }>
          key="password"
          title={`重置 ${String(record.username)} 的密码`}
          trigger={
            <Button type="link" size="small">
              重置密码
            </Button>
          }
          drawerProps={{ destroyOnHidden: true }}
          width="min(480px, 100vw)"
          submitter={{
            searchConfig: { submitText: '确认', resetText: '取消' },
          }}
          onFinish={async (data) => {
            try {
              await adminRequest(`${endpoint}/${record.id}/reset-password`, {
                method: 'POST',
                data,
              });
              message.success('临时密码已设置，该账号须重新登录并改密');
              return true;
            } catch (error) {
              message.error(backendError(error));
              return false;
            }
          }}
        >
          <ProFormText.Password
            name="new_password"
            label="临时密码"
            fieldProps={{ autoComplete: 'new-password' }}
            rules={[{ required: true, min: 8, max: 256 }]}
          />
        </DrawerForm>,
        <Popconfirm
          key="status"
          title={`确定${record.status === 'active' ? '停用' : '启用'}账号 ${String(record.username)}？`}
          onConfirm={() => void updateStatus(record)}
        >
          <Button type="link" size="small">
            {record.status === 'active' ? '停用' : '启用'}
          </Button>
        </Popconfirm>,
        <Popconfirm
          key="delete"
          title={`确定删除账号 ${String(record.username)}？`}
          onConfirm={() => void deleteRecord(record)}
        >
          <Button type="link" danger size="small">
            删除
          </Button>
        </Popconfirm>,
      ];
    },
  };

  return (
    <AdminTable
      endpoint={endpoint}
      headerTitle="管理员账号"
      actionRef={actionRef}
      columns={[...columns, actionColumn]}
      paginated
      toolBarRender={() => [
        <Button key="create" type="primary" onClick={() => setEditorOpen(true)}>
          新建账号
        </Button>,
      ]}
    >
      <AdminEditorDrawer
        open={editorOpen}
        title="新建管理员账号"
        onClose={() => setEditorOpen(false)}
        onSave={saveEditor}
      >
        <Form.Item
          label="账号"
          name="username"
          rules={[{ required: true, message: '请输入账号。' }, { max: 64 }]}
        >
          <Input autoComplete="off" />
        </Form.Item>
        <Form.Item
          label="初始密码"
          name="password"
          rules={[
            { required: true, message: '请输入初始密码。' },
            { min: 8, message: '密码至少为 8 位。' },
            { max: 256 },
          ]}
        >
          <Input.Password autoComplete="new-password" />
        </Form.Item>
        <Form.Item label="邮箱" name="email" rules={[{ type: 'email' }]}>
          <Input />
        </Form.Item>
        <Form.Item label="手机号" name="mobile">
          <Input />
        </Form.Item>
      </AdminEditorDrawer>
    </AdminTable>
  );
}
