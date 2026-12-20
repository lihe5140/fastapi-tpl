import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Form, Input, message, Popconfirm, Select } from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { adminRequest, backendError } from '@/services/backend';
import RoleAuthorizationDrawer from './components/RoleAuthorizationDrawer';

const endpoint = '/api/v1/admin/roles';

const columns: ProColumns<AdminRecord>[] = [
  { title: '角色名称', dataIndex: 'name' },
  { title: '角色编码', dataIndex: 'code', copyable: true },
  {
    title: '状态',
    dataIndex: 'status',
    valueEnum: {
      active: { text: '启用', status: 'Success' },
      disabled: { text: '停用', status: 'Default' },
    },
  },
  {
    title: '创建时间',
    dataIndex: 'created_at',
    valueType: 'dateTime',
  },
];

export default function AdminRoles() {
  const actionRef = useRef<ActionType | undefined>(undefined);
  const [editor, setEditor] = useState<{ record?: AdminRecord }>();
  const [authorizingRole, setAuthorizingRole] = useState<AdminRecord>();

  const saveEditor = async (values: Record<string, unknown>) => {
    const roleId = editor?.record?.id;
    if (roleId === undefined) {
      await adminRequest(endpoint, {
        method: 'POST',
        data: { name: values.name, code: values.code },
      });
      message.success('角色已创建。');
    } else {
      await adminRequest(`${endpoint}/${roleId}`, {
        method: 'PATCH',
        data: { name: values.name, status: values.status },
      });
      message.success('角色信息已更新。');
    }
    void actionRef.current?.reload();
  };

  const updateStatus = async (record: AdminRecord) => {
    const id = record.id;
    if (id === undefined) return;
    const nextStatus = record.status === 'active' ? 'disabled' : 'active';
    try {
      await adminRequest(`${endpoint}/${id}`, {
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
        <Button
          key="authorize"
          type="link"
          size="small"
          disabled={record.status !== 'active'}
          onClick={() => setAuthorizingRole(record)}
        >
          授权
        </Button>,
        <Button
          key="edit"
          type="link"
          size="small"
          onClick={() => setEditor({ record })}
        >
          编辑
        </Button>,
        <Popconfirm
          key="status"
          title={`确定${record.status === 'active' ? '停用' : '启用'}角色 ${String(record.name)}？`}
          onConfirm={() => void updateStatus(record)}
        >
          <Button
            type="link"
            size="small"
            disabled={
              record.code === 'super_admin' && record.status === 'active'
            }
          >
            {record.status === 'active' ? '停用' : '启用'}
          </Button>
        </Popconfirm>,
        <Popconfirm
          key="delete"
          title={`确定删除角色 ${String(record.name)}？`}
          onConfirm={() => void deleteRecord(record)}
        >
          <Button
            type="link"
            danger
            size="small"
            disabled={record.code === 'super_admin'}
          >
            删除
          </Button>
        </Popconfirm>,
      ];
    },
  };

  return (
    <AdminTable
      endpoint={endpoint}
      headerTitle="角色管理"
      actionRef={actionRef}
      columns={[...columns, actionColumn]}
      toolBarRender={() => [
        <Button key="create" type="primary" onClick={() => setEditor({})}>
          新建角色
        </Button>,
      ]}
    >
      <AdminEditorDrawer
        formKey={String(editor?.record?.id ?? 'new')}
        open={Boolean(editor)}
        title={editor?.record ? '编辑角色' : '新建角色'}
        initialValues={editor?.record}
        onClose={() => setEditor(undefined)}
        onSave={saveEditor}
      >
        <Form.Item
          label="角色名称"
          name="name"
          rules={[{ required: true, message: '请输入角色名称。' }, { max: 64 }]}
        >
          <Input />
        </Form.Item>
        {editor?.record ? (
          <Form.Item label="角色编码" name="code">
            <Input disabled />
          </Form.Item>
        ) : (
          <Form.Item
            label="角色编码"
            name="code"
            rules={[
              { required: true, message: '请输入角色编码。' },
              {
                pattern: /^[a-z][a-z0-9_]{1,63}$/,
                message: '使用小写字母开头的小写字母、数字或下划线。',
              },
            ]}
          >
            <Input />
          </Form.Item>
        )}
        {editor?.record && (
          <Form.Item label="状态" name="status" rules={[{ required: true }]}>
            <Select
              disabled={editor?.record.code === 'super_admin'}
              options={[
                { label: '启用', value: 'active' },
                { label: '停用', value: 'disabled' },
              ]}
            />
          </Form.Item>
        )}
      </AdminEditorDrawer>
      <RoleAuthorizationDrawer
        role={authorizingRole}
        onClose={() => setAuthorizingRole(undefined)}
      />
    </AdminTable>
  );
}
