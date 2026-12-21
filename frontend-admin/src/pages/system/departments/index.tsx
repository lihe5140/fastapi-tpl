import type { ActionType, ProColumns } from '@ant-design/pro-components';
import {
  Button,
  Form,
  Input,
  InputNumber,
  message,
  Popconfirm,
  Radio,
  Select,
} from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import DepartmentTreeSelect, {
  type DepartmentOption,
} from '@/components/DepartmentTreeSelect';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import Members from './components/Members';

const endpoint = '/api/v1/admin/departments';
type Editor = {
  record?: AdminRecord;
  parentId?: number;
  tree: DepartmentOption[];
  leaders: { id: number; username: string }[];
};
// 空数组在 Ant Design 表格中也会显示展开按钮。
function stripLeaves(rows: AdminRecord[]): AdminRecord[] {
  return rows.map((row) => ({
    ...row,
    children: row.children?.length ? stripLeaves(row.children) : undefined,
  }));
}

function branchKeys(rows: AdminRecord[]): number[] {
  return rows.flatMap((r) =>
    r.children?.length ? [Number(r.id), ...branchKeys(r.children)] : [],
  );
}

export default function Departments() {
  const { can } = usePermissions();
  const action = useRef<ActionType | undefined>(undefined);
  const [editor, setEditor] = useState<Editor>();
  const [members, setMembers] = useState<AdminRecord>();
  const [keys, setKeys] = useState<number[]>([]);
  const [expanded, setExpanded] = useState<React.Key[]>([]);
  const [loading, setLoading] = useState(false);
  const allOpen = keys.every((key) => expanded.includes(key));
  const open = async (record?: AdminRecord, parentId?: number) => {
    setLoading(true);
    try {
      // 搜索结果只保留命中分支，选择上级需要完整树。
      const [tree, leaders] = await Promise.all([
        getAdminModuleData<DepartmentOption[]>(endpoint),
        getAdminModuleData<Editor['leaders']>(
          '/api/v1/admin/department-leaders',
        ),
      ]);
      setEditor({ record, parentId, tree, leaders });
    } catch (e) {
      message.error(backendError(e));
    } finally {
      setLoading(false);
    }
  };
  const remove = async (row: AdminRecord) => {
    try {
      await adminRequest(`${endpoint}/${row.id}`, { method: 'DELETE' });
      message.success('部门已删除');
      action.current?.reload();
    } catch (e) {
      message.error(backendError(e));
    }
  };
  const columns: ProColumns<AdminRecord>[] = [
    {
      title: '部门名称',
      dataIndex: 'name',
      fieldProps: { placeholder: '请输入部门名称' },
    },
    { title: '部门编码', dataIndex: 'code', search: false, copyable: true },
    { title: '负责人', dataIndex: 'leader_name', search: false },
    { title: '直接成员数', dataIndex: 'member_count', search: false },
    { title: '排序', dataIndex: 'sort_order', search: false },
    {
      title: '状态',
      dataIndex: 'status',
      valueEnum: {
        active: { text: '已启用', status: 'Success' },
        disabled: { text: '已停用', status: 'Default' },
      },
    },
    {
      title: '操作',
      valueType: 'option',
      fixed: 'right',
      render: (_, row) => [
        can('system.department.create') && row.status === 'active' && (
          <Button
            key="add"
            size="small"
            type="link"
            disabled={loading}
            onClick={() => open(undefined, Number(row.id))}
          >
            新增下级
          </Button>
        ),
        can('system.department.update') && (
          <Button
            key="edit"
            size="small"
            type="link"
            disabled={loading}
            onClick={() => open(row)}
          >
            编辑
          </Button>
        ),
        can('system.account.list') && (
          <Button
            key="members"
            size="small"
            type="link"
            onClick={() => setMembers(row)}
          >
            查看成员
          </Button>
        ),
        can('system.department.delete') && (
          <Popconfirm
            key="delete"
            title={`确认删除「${row.name}」？`}
            onConfirm={() => remove(row)}
          >
            <Button size="small" type="link" danger>
              删除
            </Button>
          </Popconfirm>
        ),
      ],
    },
  ];
  const record = editor?.record;
  return (
    <AdminTable
      endpoint={endpoint}
      headerTitle="部门管理"
      form={{ name: 'departmentSearch' }}
      postData={stripLeaves}
      rowKey="id"
      actionRef={action}
      filters={['name', 'status']}
      columns={columns}
      onRecordsLoaded={(rows) => {
        const ids = branchKeys(rows);
        setKeys(ids);
        setExpanded(ids);
      }}
      expandable={{
        expandedRowKeys: expanded,
        onExpandedRowsChange: (ids) => setExpanded([...ids]),
      }}
      toolBarRender={() => [
        <Button
          key="expand"
          disabled={!keys.length}
          onClick={() => setExpanded(allOpen ? [] : keys)}
        >
          {keys.length && allOpen ? '收起全部' : '展开全部'}
        </Button>,
        can('system.department.create') && (
          <Button
            key="create"
            type="primary"
            loading={loading}
            onClick={() => open()}
          >
            新增部门
          </Button>
        ),
      ]}
    >
      {members && <Members row={members} close={() => setMembers(undefined)} />}
      {editor && (
        <AdminEditorDrawer
          compact
          open
          title={
            record ? '编辑部门' : editor.parentId ? '新增下级部门' : '新增部门'
          }
          onClose={() => setEditor(undefined)}
          initialValues={{
            parent_id: editor.parentId,
            status: 'active',
            sort_order: 0,
            ...record,
          }}
          onSave={async (fields) => {
            const data = {
              ...fields,
              code: fields.code || undefined,
              parent_id: fields.parent_id ?? null,
              leader_id: fields.leader_id ?? null,
              phone: fields.phone || null,
              email: fields.email || null,
              remark: fields.remark || null,
            };
            await adminRequest(record ? `${endpoint}/${record.id}` : endpoint, {
              method: record ? 'PATCH' : 'POST',
              data,
            });
            message.success('部门已保存');
            action.current?.reload();
          }}
        >
          <Form.Item name="parent_id" label="上级部门">
            <DepartmentTreeSelect
              rows={editor.tree}
              exclude={record ? Number(record.id) : undefined}
              placeholder="顶级部门"
            />
          </Form.Item>
          <Form.Item
            name="name"
            label="部门名称"
            rules={[
              { required: true, whitespace: true, message: '请输入部门名称' },
            ]}
          >
            <Input maxLength={64} />
          </Form.Item>
          <Form.Item
            name="code"
            label="部门编码"
            rules={[
              { required: !!record, message: '请输入部门编码' },
              {
                pattern: /^[A-Za-z0-9_-]+$/,
                message: '仅支持字母、数字、下划线和短横线',
              },
            ]}
          >
            <Input maxLength={64} placeholder="留空自动生成" />
          </Form.Item>
          <Form.Item name="leader_id" label="负责人">
            <Select
              allowClear
              placeholder="请选择负责人"
              showSearch={{ optionFilterProp: 'label' }}
              options={editor.leaders.map((o) => ({
                value: o.id,
                label: o.username,
              }))}
            />
          </Form.Item>
          <Form.Item name="phone" label="联系电话">
            <Input maxLength={32} />
          </Form.Item>
          <Form.Item
            name="email"
            label="联系邮箱"
            rules={[{ type: 'email', message: '请输入有效的邮箱地址' }]}
          >
            <Input maxLength={128} />
          </Form.Item>
          <Form.Item
            name="sort_order"
            label="排序"
            rules={[{ required: true, message: '请输入排序值' }]}
          >
            <InputNumber min={0} max={999999} precision={0} />
          </Form.Item>
          <Form.Item name="status" label="状态">
            <Radio.Group
              optionType="button"
              buttonStyle="solid"
              options={[
                { label: '已启用', value: 'active' },
                { label: '已禁用', value: 'disabled' },
              ]}
            />
          </Form.Item>
          <Form.Item name="remark" label="备注">
            <Input.TextArea rows={3} maxLength={500} showCount />
          </Form.Item>
        </AdminEditorDrawer>
      )}
    </AdminTable>
  );
}
