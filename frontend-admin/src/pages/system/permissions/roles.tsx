import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Form, Input, message, Popconfirm, Switch } from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import { usePermissions } from '../usePermissions';
import PermissionTree, {
  type PermissionNode,
} from './components/PermissionTree';

const endpoint = '/api/v1/admin/roles';

const columns: ProColumns<AdminRecord>[] = [
  { title: '角色名称', dataIndex: 'name' },
  { title: '角色编码', dataIndex: 'code', copyable: true },
  { title: '成员数量', dataIndex: 'member_count' },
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
  const { can } = usePermissions();
  const [editor, setEditor] = useState<{
    record?: AdminRecord;
    tree?: PermissionNode[];
  }>();
  const [opening, setOpening] = useState(false);
  const openEditor = async (record?: AdminRecord) => {
    if (opening) return;
    setOpening(true);
    try {
      const grant = can('system.role.grant') && record?.code !== 'super_admin';
      const [detail, tree] = await Promise.all([
        record && grant
          ? getAdminModuleData<AdminRecord>(`${endpoint}/${record.id}`)
          : record,
        grant
          ? getAdminModuleData<PermissionNode[]>(
              '/api/v1/admin/role-permission-tree',
            )
          : undefined,
      ]);
      setEditor({ record: detail, tree });
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setOpening(false);
    }
  };
  const saveEditor = async (values: Record<string, unknown>) => {
    const record = editor?.record;
    await adminRequest(record ? `${endpoint}/${record.id}` : endpoint, {
      method: record ? 'PATCH' : 'POST',
      data: {
        name: values.name,
        ...(!record && { code: values.code }),
        status: values.enabled ? 'active' : 'disabled',
        ...(editor?.tree &&
          (!record ||
            JSON.stringify(values.permissions) !==
              JSON.stringify(record.permissions)) && {
            permissions: values.permissions ?? [],
          }),
      },
    });
    message.success(record ? '角色已更新。' : '角色已创建。');
    void actionRef.current?.reload();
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
        can('system.role.update') && record.manageable === true && (
          <Button
            key="edit"
            type="link"
            size="small"
            disabled={opening}
            onClick={() => void openEditor(record)}
          >
            编辑
          </Button>
        ),
        can('system.role.delete') &&
          record.manageable === true &&
          record.code !== 'super_admin' && (
            <Popconfirm
              key="delete"
              title={`确定删除角色 ${String(record.name)}？`}
              onConfirm={() => void deleteRecord(record)}
            >
              <Button
                type="link"
                danger
                size="small"
                disabled={Number(record.member_count) > 0}
                title={
                  Number(record.member_count) > 0
                    ? '请先调整成员角色'
                    : undefined
                }
              >
                删除
              </Button>
            </Popconfirm>
          ),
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
        can('system.role.create') && (
          <Button
            key="create"
            type="primary"
            disabled={opening}
            onClick={() => void openEditor()}
          >
            新建角色
          </Button>
        ),
      ]}
    >
      <AdminEditorDrawer
        formKey={String(editor?.record?.id ?? 'new')}
        open={Boolean(editor)}
        title={editor?.record ? '编辑角色' : '新建角色'}
        width={820}
        initialValues={{
          ...editor?.record,
          enabled: editor?.record?.status !== 'disabled',
        }}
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
        <Form.Item
          label="角色状态"
          name="enabled"
          valuePropName="checked"
          extra={
            Number(editor?.record?.member_count) > 0 &&
            editor?.record?.code !== 'super_admin'
              ? '停用会撤销所有成员的登录会话，保留成员关系。'
              : undefined
          }
        >
          <Switch
            disabled={editor?.record?.code === 'super_admin'}
            checkedChildren="启用"
            unCheckedChildren="停用"
          />
        </Form.Item>
        {editor?.record?.code === 'super_admin' && (
          <p>超级管理员拥有全部权限，内置授权不可修改。</p>
        )}
        {editor?.tree && (
          <Form.Item label="菜单与操作权限" name="permissions">
            <PermissionTree nodes={editor.tree} />
          </Form.Item>
        )}
      </AdminEditorDrawer>
    </AdminTable>
  );
}
