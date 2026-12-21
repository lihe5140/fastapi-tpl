import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { useQuery } from '@tanstack/react-query';
import {
  Button,
  Descriptions,
  Drawer,
  Form,
  Input,
  message,
  Popconfirm,
  Space,
  Tag,
} from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import DepartmentTreeSelect, {
  type DepartmentOption,
} from '@/components/DepartmentTreeSelect';
import {
  type DictOption,
  DictSelect,
  OptionTag,
} from '@/components/Dictionary';
import PrivateFileSelect from '@/components/PrivateFileSelect';
import { useAsyncEditor } from '@/hooks/useAsyncEditor';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';

const endpoint = '/api/v1/admin/assets';
const dictionary = 'asset_category';
type Detail = AdminRecord & {
  name: string;
  status: string;
  category?: string;
  department_id?: number;
  file_code?: string;
  filename?: string;
  has_attachment: boolean;
};
type Editor = { mode: 'create' | 'edit' | 'detail'; row?: Detail };

function departmentLabels(
  rows: DepartmentOption[],
  parent = '',
): Record<number, string> {
  const names: Record<number, string> = {};
  for (const row of rows) {
    const label = parent + row.name;
    names[row.id] = label;
    Object.assign(names, departmentLabels(row.children, `${label} / `));
  }
  return names;
}

export default function Assets() {
  const { can, accountId } = usePermissions();
  const action = useRef<ActionType | undefined>(undefined);
  const { editor, open, drawerProps } = useAsyncEditor<Editor>();
  const [selected, setSelected] = useState<number[]>([]);
  const [busy, setBusy] = useState(false);
  const row = editor?.row;
  const assign = can('system.department.assign');
  const dict = can('dict.options');
  const departments = useQuery({
    queryKey: ['asset-departments', accountId],
    enabled: assign && can('assets.list'),
    queryFn: () =>
      getAdminModuleData<DepartmentOption[]>(
        '/api/v1/admin/department-options',
      ),
    gcTime: 0,
    retry: false,
  });
  const names = departmentLabels(departments.data ?? []);
  const department = (id: unknown) =>
    id ? (names[Number(id)] ?? `部门 #${id}`) : '—';
  const categories = useQuery({
    queryKey: ['asset-categories', accountId],
    enabled: dict && can('assets.list'),
    queryFn: () =>
      getAdminModuleData<DictOption[]>(
        `/api/v1/admin/dictionaries/${dictionary}`,
      ),
    gcTime: 0,
    retry: false,
  });
  const category = (value: unknown) => {
    const option = categories.data?.find(
      (item) => String(item.value) === String(value),
    );
    return option ? <OptionTag option={option} /> : value ? String(value) : '—';
  };
  const view = (id: unknown, mode: 'edit' | 'detail') =>
    open({ mode }, async () => ({
      mode,
      row: await getAdminModuleData<Detail>(`${endpoint}/${id}`),
    }));
  const refresh = () => {
    setSelected([]);
    void action.current?.reload();
  };
  const execute = async (url: string, method: string, data?: unknown) => {
    if (busy) return;
    setBusy(true);
    try {
      await adminRequest(url, { method, data });
      message.success('操作成功');
      refresh();
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setBusy(false);
    }
  };
  const change = (ids: number[], active: boolean) =>
    execute(`${endpoint}/batch-status`, 'POST', {
      ids,
      status: active ? 'active' : 'disabled',
    });
  const columns: ProColumns<AdminRecord>[] = [
    {
      title: '资产编号',
      dataIndex: 'id',
      search: false,
      sorter: true,
      width: 112,
    },
    {
      title: '资产名称',
      dataIndex: 'name',
      sorter: true,
      ellipsis: true,
      width: 200,
    },
    {
      title: '分类',
      dataIndex: 'category',
      search: dict,
      valueType: 'select',
      fieldProps: {
        options: categories.data ?? [],
        loading: categories.isLoading,
      },
      render: (_, item) => category(item.category),
    },
    {
      title: '归属部门',
      dataIndex: 'department_id',
      search: assign,
      valueType: 'select',
      fieldProps: {
        options: Object.entries(names).map(([value, label]) => ({
          value,
          label,
        })),
        loading: departments.isLoading,
      },
      render: (_, item) => department(item.department_id),
    },
    {
      title: '状态',
      dataIndex: 'status',
      valueType: 'select',
      valueEnum: {
        active: { text: '启用', status: 'Success' },
        disabled: { text: '停用', status: 'Default' },
      },
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      valueType: 'dateTime',
      sorter: true,
      search: false,
    },
    {
      title: '创建日期',
      dataIndex: 'created',
      valueType: 'dateRange',
      hideInTable: true,
      search: {
        transform: (dates: string[]) => ({
          created_from: dates[0],
          created_to: dates[1],
        }),
      },
    },
    {
      title: '操作',
      valueType: 'option',
      fixed: 'right',
      render: (_, item) => {
        const active = item.status === 'active';
        return [
          can('assets.detail') && (
            <a key="view" onClick={() => view(item.id, 'detail')}>
              详情
            </a>
          ),
          can('assets.update') && can('assets.detail') && (
            <a key="edit" onClick={() => view(item.id, 'edit')}>
              编辑
            </a>
          ),
          can('assets.status') && (
            <Popconfirm
              key="status"
              title={`确认${active ? '停用' : '启用'}该资产？`}
              onConfirm={() => change([Number(item.id)], !active)}
            >
              <a>{active ? '停用' : '启用'}</a>
            </Popconfirm>
          ),
          can('assets.delete') && (
            <Popconfirm
              key="delete"
              title="确认删除资产并解除附件关联？"
              onConfirm={() => execute(`${endpoint}/${item.id}`, 'DELETE')}
            >
              <Button danger size="small" type="link">
                删除
              </Button>
            </Popconfirm>
          ),
        ];
      },
    },
  ];
  return (
    <AdminTable
      headerTitle="资产登记"
      endpoint={endpoint}
      paginated
      actionRef={action}
      columns={columns}
      filters={[
        'name',
        'category',
        'status',
        'department_id',
        'created_from',
        'created_to',
      ]}
      sortFields={['id', 'name', 'created_at']}
      rowSelection={
        can('assets.status')
          ? {
              selectedRowKeys: selected.map(String),
              onChange: (keys) => setSelected(keys.map(Number)),
            }
          : false
      }
      onChange={() => setSelected([])}
      onSubmit={() => setSelected([])}
      onReset={() => setSelected([])}
      toolBarRender={() => [
        selected.length > 0 && can('assets.status') && (
          <Space key="batch">
            {[true, false].map((active) => (
              <Popconfirm
                key={String(active)}
                title={`确认${active ? '启用' : '停用'}选中的 ${selected.length} 条资产？`}
                onConfirm={() => change(selected, active)}
              >
                <Button disabled={busy || selected.length > 100}>
                  批量{active ? '启用' : '停用'}
                </Button>
              </Popconfirm>
            ))}
          </Space>
        ),
        can('assets.create') && (
          <Button
            type="primary"
            key="create"
            onClick={() => open({ mode: 'create' })}
          >
            登记资产
          </Button>
        ),
      ]}
    >
      {editor?.mode === 'detail' ? (
        <Drawer
          title="资产详情"
          open
          onClose={drawerProps.onClose}
          loading={drawerProps.loading}
        >
          {drawerProps.error ? (
            <Button onClick={drawerProps.onRetry}>
              {drawerProps.error}，重试
            </Button>
          ) : (
            row && (
              <Descriptions
                column={1}
                items={[
                  { key: 'id', label: '资产编号', children: String(row.id) },
                  { key: 'name', label: '资产名称', children: row.name },
                  {
                    key: 'category',
                    label: '资产分类',
                    children: category(row.category),
                  },
                  {
                    key: 'department',
                    label: '归属部门',
                    children: department(row.department_id),
                  },
                  {
                    key: 'status',
                    label: '状态',
                    children: (
                      <Tag
                        color={row.status === 'active' ? 'green' : 'default'}
                      >
                        {row.status === 'active' ? '启用' : '停用'}
                      </Tag>
                    ),
                  },
                  {
                    key: 'attachment',
                    label: '附件',
                    children:
                      row.filename ??
                      (row.has_attachment ? '已关联私有附件' : '—'),
                  },
                ]}
              />
            )
          )}
        </Drawer>
      ) : (
        <AdminEditorDrawer
          {...drawerProps}
          title={row ? '编辑资产' : '登记资产'}
          formKey={String(row?.id ?? 'new')}
          initialValues={row}
          onSave={async (values) => {
            const data: Record<string, unknown> = { name: values.name };
            for (const key of ['category', 'department_id', 'file_code']) {
              if (
                key in values &&
                (values[key] ?? null) !== (row?.[key] ?? null)
              )
                data[key] = values[key] ?? null;
            }
            await adminRequest(row ? `${endpoint}/${row.id}` : endpoint, {
              method: row ? 'PUT' : 'POST',
              data,
            });
            message.success('资产已保存');
            refresh();
          }}
        >
          <Form.Item
            label="资产名称"
            name="name"
            rules={[{ required: true, whitespace: true, max: 100 }]}
          >
            <Input maxLength={100} placeholder="请输入资产名称" />
          </Form.Item>
          {dict && (
            <Form.Item label="资产分类" name="category">
              <DictSelect
                code={dictionary}
                placeholder="请选择分类"
                allowClear
              />
            </Form.Item>
          )}
          {assign && (
            <Form.Item
              label="归属部门"
              name="department_id"
              help={
                departments.isError
                  ? backendError(departments.error)
                  : undefined
              }
            >
              <DepartmentTreeSelect
                rows={departments.data ?? []}
                loading={departments.isLoading}
              />
            </Form.Item>
          )}
          {can('files.list') && (
            <Form.Item
              name="file_code"
              label="附件"
              extra={
                row?.has_attachment && !row.file_code
                  ? '已关联他人私有文件，选择新文件将替换关联。'
                  : '上传完成后，从列表选择一个本人文件。'
              }
            >
              <PrivateFileSelect
                initialFile={
                  row?.file_code && row.filename
                    ? { file_code: row.file_code, original_name: row.filename }
                    : undefined
                }
              />
            </Form.Item>
          )}
        </AdminEditorDrawer>
      )}
    </AdminTable>
  );
}
