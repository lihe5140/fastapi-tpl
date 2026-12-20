import type { ActionType, ProColumns } from '@ant-design/pro-components';
import {
  Button,
  Form,
  Input,
  InputNumber,
  message,
  Popconfirm,
  Select,
  Switch,
} from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { adminRequest, backendError } from '@/services/backend';
import { usePermissions } from '../usePermissions';

const endpoint = '/api/v1/admin/menus';

const columns: ProColumns<AdminRecord>[] = [
  { title: '菜单名称', dataIndex: 'name' },
  { title: '菜单编码', dataIndex: 'code', copyable: true },
  { title: '路由路径', dataIndex: 'path', copyable: true },
  {
    title: '菜单类型',
    dataIndex: 'menu_type',
    valueEnum: {
      catalog: '目录',
      menu: '页面菜单',
      link: '外链',
    },
  },
  {
    title: '状态',
    dataIndex: 'status',
    valueEnum: {
      active: { text: '启用', status: 'Success' },
      disabled: { text: '停用', status: 'Default' },
    },
  },
  { title: '排序', dataIndex: 'sort_order', search: false },
];

function flattenMenus(items: AdminRecord[]): AdminRecord[] {
  return items.flatMap((item) => [item, ...flattenMenus(item.children ?? [])]);
}

export default function AdminMenus() {
  const { can } = usePermissions();
  const actionRef = useRef<ActionType | undefined>(undefined);
  const [editor, setEditor] = useState<{ record?: AdminRecord }>();
  const [menuRecords, setMenuRecords] = useState<AdminRecord[]>([]);

  const saveEditor = async (values: Record<string, unknown>) => {
    const menuType = String(values.menu_type ?? 'menu');
    const body = {
      code: values.code,
      name: values.name,
      parent_id: values.parent_id ? Number(values.parent_id) : null,
      path: menuType === 'menu' ? values.path || null : null,
      icon: values.icon || null,
      menu_type: menuType,
      is_visible: values.is_visible !== false,
      external_url: menuType === 'link' ? values.external_url || null : null,
      target: menuType === 'link' ? values.target || '_blank' : null,
      hide_children_in_menu: values.hide_children_in_menu === true,
      flat_menu: values.flat_menu === true,
      hide_in_breadcrumb: values.hide_in_breadcrumb === true,
      sort_order: Number(values.sort_order ?? 0),
      status: values.status ?? 'active',
    };
    const menuId = editor?.record?.id;
    if (menuId === undefined) {
      await adminRequest(endpoint, {
        method: 'POST',
        data: body,
      });
      message.success('菜单已创建。');
    } else {
      await adminRequest(`${endpoint}/${menuId}`, {
        method: 'PATCH',
        data: body,
      });
      message.success('菜单信息已更新。');
    }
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
        can('system.menu.update') && (
          <Button
            key="edit"
            type="link"
            size="small"
            onClick={() => setEditor({ record })}
          >
            编辑
          </Button>
        ),
        can('system.menu.delete') && !record.bound && (
          <Popconfirm
            key="delete"
            title={`确定删除菜单 ${String(record.name)}？`}
            onConfirm={() => void deleteRecord(record)}
          >
            <Button type="link" danger size="small">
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
      headerTitle="菜单管理"
      actionRef={actionRef}
      columns={[...columns, actionColumn]}
      onRecordsLoaded={setMenuRecords}
      expandable={{}}
      toolBarRender={() => [
        can('system.menu.create') && (
          <Button key="create" type="primary" onClick={() => setEditor({})}>
            新建菜单
          </Button>
        ),
      ]}
    >
      <AdminEditorDrawer
        formKey={String(editor?.record?.id ?? 'new')}
        open={Boolean(editor)}
        title={editor?.record ? '编辑菜单' : '新建菜单'}
        initialValues={
          editor?.record ?? {
            status: 'active',
            menu_type: 'menu',
            is_visible: true,
            target: '_blank',
            sort_order: 0,
          }
        }
        onClose={() => setEditor(undefined)}
        onSave={saveEditor}
      >
        <Form.Item
          label="菜单编码"
          name="code"
          rules={[
            { required: true, message: '请输入稳定的菜单编码。' },
            {
              pattern: /^[A-Za-z][A-Za-z0-9_.:-]*$/,
              message:
                '以英文字母开头，可包含字母、数字、下划线、点、冒号和连字符。',
            },
          ]}
        >
          <Input disabled={editor?.record?.bound === true} />
        </Form.Item>
        <Form.Item
          label="菜单名称"
          name="name"
          rules={[
            { required: true, message: '请输入中文菜单名称。' },
            { max: 64 },
            {
              pattern: /[\u4e00-\u9fff]/,
              message: '菜单名称至少包含一个中文字符。',
            },
          ]}
        >
          <Input />
        </Form.Item>
        <Form.Item label="父级菜单" name="parent_id">
          <Select
            allowClear
            placeholder="顶级菜单"
            options={flattenMenus(menuRecords)
              .filter((item) => item.id !== editor?.record?.id)
              .map((item) => ({
                label: `${String(item.name)} (${String(item.code)})`,
                value: item.id,
              }))}
          />
        </Form.Item>
        <Form.Item
          label="菜单类型"
          name="menu_type"
          rules={[{ required: true }]}
        >
          <Select
            disabled={editor?.record?.bound === true}
            options={[
              { label: '目录', value: 'catalog' },
              { label: '页面菜单', value: 'menu' },
              { label: '外链', value: 'link' },
            ]}
          />
        </Form.Item>
        <Form.Item label="静态路由路径（页面菜单填写）" name="path">
          <Input placeholder="例如 /admin/accounts" />
        </Form.Item>
        <Form.Item label="外链地址（外链菜单填写）" name="external_url">
          <Input placeholder="https://example.com" />
        </Form.Item>
        <Form.Item label="外链打开方式" name="target">
          <Select
            options={[
              { label: '当前窗口', value: '_self' },
              { label: '新窗口', value: '_blank' },
            ]}
          />
        </Form.Item>
        <Form.Item label="图标名称" name="icon">
          <Input placeholder="例如 AppstoreOutlined" />
        </Form.Item>
        <Form.Item
          label="排序值"
          name="sort_order"
          rules={[{ type: 'number', min: 0 }]}
        >
          <InputNumber min={0} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item label="状态" name="status" rules={[{ required: true }]}>
          <Select
            options={[
              { label: '启用', value: 'active' },
              { label: '停用', value: 'disabled' },
            ]}
          />
        </Form.Item>
        <Form.Item
          label="是否显示在菜单"
          name="is_visible"
          valuePropName="checked"
        >
          <Switch checkedChildren="显示" unCheckedChildren="隐藏" />
        </Form.Item>
        <Form.Item
          label="隐藏子菜单"
          name="hide_children_in_menu"
          valuePropName="checked"
        >
          <Switch checkedChildren="是" unCheckedChildren="否" />
        </Form.Item>
        <Form.Item label="平铺子菜单" name="flat_menu" valuePropName="checked">
          <Switch checkedChildren="是" unCheckedChildren="否" />
        </Form.Item>
        <Form.Item
          label="面包屑中隐藏"
          name="hide_in_breadcrumb"
          valuePropName="checked"
        >
          <Switch checkedChildren="是" unCheckedChildren="否" />
        </Form.Item>
      </AdminEditorDrawer>
    </AdminTable>
  );
}
