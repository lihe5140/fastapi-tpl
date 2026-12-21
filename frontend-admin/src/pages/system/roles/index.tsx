import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Form, Input, message, Popconfirm, Radio } from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import PermissionTree, {
  type PermissionNode,
} from './components/PermissionTree';

import './roles.css';

const endpoint = '/api/v1/admin/roles';

const columns: ProColumns<AdminRecord>[] = [
  {
    title: '关键词',
    dataIndex: 'keyword',
    hideInTable: true,
    fieldProps: { placeholder: '角色名称、编码或备注' },
  },
  { title: '角色名称', dataIndex: 'name', search: false },
  { title: '角色编码', dataIndex: 'code', copyable: true, search: false },
  { title: '成员数量', dataIndex: 'member_count', search: false },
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
    search: false,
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
        remark: values.remark || null,
        status: values.status,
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
      paginated
      pageSizeOptions={[10, 20, 50, 100]}
      filters={['keyword', 'status']}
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
        title={editor?.record ? '编辑' : '新增'}
        width={518}
        compact
        confirmText="确认"
        initialValues={{ status: 'active', ...editor?.record }}
        onClose={() => setEditor(undefined)}
        onSave={saveEditor}
      >
        <Form.Item
          label="角色名称"
          name="name"
          rules={[
            { required: true, whitespace: true, message: '请输入角色名称。' },
            { max: 64 },
          ]}
        >
          <Input variant="outlined" placeholder="请输入" maxLength={64} />
        </Form.Item>
        <Form.Item
          label="状态"
          name="status"
          extra={
            Number(editor?.record?.member_count) > 0 &&
            editor?.record?.code !== 'super_admin'
              ? '停用后所有成员须在角色重新启用后登录。'
              : undefined
          }
        >
          <Radio.Group
            buttonStyle="solid"
            optionType="button"
            disabled={editor?.record?.code === 'super_admin'}
            options={[
              { label: '已启用', value: 'active' },
              { label: '已禁用', value: 'disabled' },
            ]}
          />
        </Form.Item>
        <Form.Item label="备注" name="remark" className="role-remark-field">
          <Input.TextArea
            variant="outlined"
            placeholder="请输入"
            rows={2}
            maxLength={500}
          />
        </Form.Item>
        {editor?.record?.code === 'super_admin' && (
          <Form.Item label="授权">
            超级管理员拥有全部权限，内置授权不可修改。
          </Form.Item>
        )}
        {editor?.tree && (
          <Form.Item
            label="授权"
            className="role-permission-field"
            name="permissions"
          >
            <PermissionTree nodes={editor.tree} />
          </Form.Item>
        )}
      </AdminEditorDrawer>
    </AdminTable>
  );
}
