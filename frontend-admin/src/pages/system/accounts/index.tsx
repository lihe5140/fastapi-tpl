import {
  type ActionType,
  DrawerForm,
  type ProColumns,
  ProFormText,
} from '@ant-design/pro-components';
import {
  Button,
  Dropdown,
  Form,
  Input,
  Modal,
  message,
  Select,
  Switch,
} from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import DepartmentTreeSelect, {
  type DepartmentOption,
} from '@/components/DepartmentTreeSelect';
import { useAsyncEditor } from '@/hooks/useAsyncEditor';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import DepartmentFilter from './components/DepartmentFilter';

type Option = { id: number; name: string };
const endpoint = '/api/v1/admin/accounts';

const columns: ProColumns<AdminRecord>[] = [
  {
    title: '关键词',
    dataIndex: 'keyword',
    hideInTable: true,
    fieldProps: { placeholder: '账号、邮箱或手机号' },
  },
  { title: '账号', dataIndex: 'username', copyable: true, search: false },
  {
    title: '所属角色',
    dataIndex: 'role_name',
    fieldProps: { placeholder: '请输入角色名称' },
  },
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
  const { can, accountId } = usePermissions();
  const {
    editor,
    open: startEditor,
    drawerProps,
  } = useAsyncEditor<{
    record?: AdminRecord;
    options: Option[];
    departments: DepartmentOption[];
  }>();
  const record = editor?.record;
  const self = record?.id === accountId;
  const assign = can('system.role.options');
  const assignDepartment = can('system.department.assign');
  const [departments, setDepartments] = useState<DepartmentOption[]>();
  const [departmentId, setDepartmentId] = useState<number>();
  const departmentColumns: ProColumns<AdminRecord>[] = [
    {
      title: '查询范围',
      dataIndex: 'include_children',
      hideInTable: true,
      valueType: 'select',
      valueEnum: { false: '仅当前部门', true: '包含下级' },
      fieldProps: { placeholder: '仅当前部门' },
    },
    {
      title: '所属部门',
      dataIndex: 'department_path',
      search: false,
      ellipsis: true,
      width: 210,
      renderText: (value) => value || '未分配',
    },
  ];
  const openEditor = (record?: AdminRecord) => {
    startEditor({ record, options: [], departments: [] }, async () => {
      const [options, choices] = await Promise.all([
        assign
          ? getAdminModuleData<Option[]>('/api/v1/admin/role-options')
          : [],
        assignDepartment
          ? getAdminModuleData<DepartmentOption[]>(
              '/api/v1/admin/department-options',
            )
          : [],
      ]);
      return { record, options, departments: choices };
    });
  };
  const saveEditor = async (values: Record<string, unknown>) => {
    const status = values.enabled ? 'active' : 'disabled';
    await adminRequest(record ? `${endpoint}/${record.id}` : endpoint, {
      method: record ? 'PATCH' : 'POST',
      data: {
        ...(!record && {
          username: values.username,
          password: values.password,
        }),
        ...(assignDepartment &&
        (values.department_id ?? null) !== (record?.department_id ?? null)
          ? { department_id: values.department_id ?? null }
          : {}),
        email: values.email || null,
        mobile: values.mobile || null,
        ...(!record || values.role_id !== record.role_id
          ? { role_id: values.role_id }
          : {}),
        ...(!record || record.status !== status ? { status } : {}),
      },
    });
    message.success(record ? '管理员账号已更新。' : '管理员账号已创建。');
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
      if (!record.manageable) return [];
      const confirm = (title: string, onOk: () => Promise<void>) =>
        Modal.confirm({ title, onOk, okText: '确认', cancelText: '取消' });
      const items = [];
      if (can('system.account.revoke_sessions'))
        items.push({
          key: 'sessions',
          label: '撤销会话',
          onClick: () =>
            confirm(
              `撤销 ${record.username} 在所有设备上的会话？`,
              async () => {
                try {
                  await adminRequest(`${endpoint}/${record.id}/sessions`, {
                    method: 'DELETE',
                  });
                  message.success('会话已撤销。');
                } catch (error) {
                  message.error(backendError(error));
                }
              },
            ),
        });
      if (record.id !== accountId && can('system.account.status')) {
        const label = record.status === 'active' ? '停用' : '启用';
        items.push({
          key: 'status',
          label,
          onClick: () =>
            confirm(`确定${label}账号 ${record.username}？`, () =>
              updateStatus(record),
            ),
        });
      }
      if (record.id !== accountId && can('system.account.delete'))
        items.push({
          key: 'delete',
          danger: true,
          label: '删除',
          onClick: () =>
            confirm(`确定删除账号 ${record.username}？`, () =>
              deleteRecord(record),
            ),
        });
      return [
        can('system.account.update') && (
          <Button
            key="edit"
            type="link"
            size="small"
            onClick={() => openEditor(record)}
          >
            编辑
          </Button>
        ),
        can('system.account.reset_password') && (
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
          </DrawerForm>
        ),
        items.length > 0 && (
          <Dropdown key="more" trigger={['click']} menu={{ items }}>
            <Button type="link" size="small">
              更多 ▾
            </Button>
          </Dropdown>
        ),
      ];
    },
  };

  return (
    <AdminTable
      endpoint={endpoint}
      headerTitle="管理员账号"
      sidebar={
        <DepartmentFilter
          rows={departments}
          value={departmentId}
          onChange={setDepartmentId}
        />
      }
      params={{ department_id: departmentId }}
      onReset={() => setDepartmentId(undefined)}
      pageSizeOptions={[10, 20, 50, 100]}
      form={{ name: 'accountSearch' }}
      actionRef={actionRef}
      columns={[
        ...columns.slice(0, 3),
        ...departmentColumns,
        ...columns.slice(3),
        actionColumn,
      ]}
      onRecordsLoaded={(_, page) =>
        setDepartments(
          (page as { department_options?: DepartmentOption[] })
            ?.department_options ?? [],
        )
      }
      paginated
      filters={[
        'keyword',
        'role_name',
        'department_id',
        'include_children',
        'status',
      ]}
      toolBarRender={() => [
        can('system.account.create') && assign && (
          <Button key="create" type="primary" onClick={() => openEditor()}>
            新建账号
          </Button>
        ),
      ]}
    >
      <AdminEditorDrawer
        formKey={String(record?.id ?? 'new')}
        initialValues={{ ...record, enabled: record?.status !== 'disabled' }}
        title={record ? '编辑管理员账号' : '新建管理员账号'}
        {...drawerProps}
        onSave={saveEditor}
      >
        <Form.Item
          label="账号"
          name="username"
          rules={[{ required: true, message: '请输入账号。' }, { max: 64 }]}
        >
          <Input autoComplete="off" disabled={!!record} />
        </Form.Item>
        {!record && (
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
        )}
        <Form.Item
          label="所属角色"
          name="role_id"
          rules={[{ required: true, message: '请选择角色。' }]}
        >
          <Select
            disabled={!assign || self}
            placeholder="请选择启用中的角色"
            options={[
              ...(editor?.options ?? []).map((o) => ({
                label: o.name,
                value: o.id,
              })),
              ...(record?.role_id &&
              !editor?.options.some((o) => o.id === record.role_id)
                ? [
                    {
                      label: String(record.role_name),
                      value: Number(record.role_id),
                      disabled: true,
                    },
                  ]
                : []),
            ]}
          />
        </Form.Item>
        {assignDepartment ? (
          <Form.Item label="所属部门" name="department_id">
            <DepartmentTreeSelect
              rows={editor?.departments ?? []}
              placeholder="未分配"
            />
          </Form.Item>
        ) : (
          record && (
            <Form.Item label="所属部门">
              <Input
                readOnly
                value={String(record.department_path || '未分配')}
              />
            </Form.Item>
          )
        )}
        <Form.Item label="邮箱" name="email" rules={[{ type: 'email' }]}>
          <Input />
        </Form.Item>
        <Form.Item label="手机号" name="mobile">
          <Input />
        </Form.Item>
        <Form.Item label="账号状态" name="enabled" valuePropName="checked">
          <Switch
            disabled={!!record && (self || !can('system.account.status'))}
            checkedChildren="启用"
            unCheckedChildren="停用"
          />
        </Form.Item>
      </AdminEditorDrawer>
    </AdminTable>
  );
}
