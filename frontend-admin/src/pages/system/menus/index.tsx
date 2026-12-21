import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { useModel } from '@umijs/max';
import { Button, message, Popconfirm, Space } from 'antd';
import { useRef, useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { menuIcons } from '@/components/menuIcons';
import { usePermissions } from '@/hooks/usePermissions';
import { adminRequest, backendError } from '@/services/backend';
import MenuFields from './components/MenuFields';

const endpoint = '/api/v1/admin/menus';

const columns: ProColumns<AdminRecord>[] = [
  {
    title: '菜单名称',
    dataIndex: 'name',
    render: (_, record) => (
      <Space>
        {menuIcons[String(record.icon)]}
        {String(record.name)}
      </Space>
    ),
  },
  { title: '菜单编码', dataIndex: 'code', copyable: true },
  {
    title: '路由或链接地址',
    dataIndex: 'path',
    ellipsis: true,
    copyable: true,
    renderText: (path, record) =>
      record.menu_type === 'link' ? record.external_url : path,
  },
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
  const { setInitialState } = useModel('@@initialState');
  const [expanded, setExpanded] = useState<React.Key[]>([]);
  const refresh = () => {
    void actionRef.current?.reload();
    void setInitialState((state) => ({
      ...state,
      menuRevision: (state?.menuRevision ?? 0) + 1,
    }));
  };
  const { can } = usePermissions();
  const actionRef = useRef<ActionType | undefined>(undefined);
  const [editor, setEditor] = useState<{
    record?: AdminRecord;
    parentId?: AdminRecord['id'];
  }>();
  const [menuRecords, setMenuRecords] = useState<AdminRecord[]>();

  const all = flattenMenus(menuRecords ?? []);
  const expandableIds = all
    .filter((r) => r.children?.length)
    .map((r) => String(r.id));
  const codes = new Set(all.map((r) => String(r.code)));
  const saveEditor = async (values: Record<string, unknown>) => {
    const menuType = String(values.menu_type ?? 'menu');
    const body = {
      code: values.code,
      name: values.name,
      parent_id: values.parent_id ? Number(values.parent_id) : null,
      path: menuType !== 'link' ? values.path || null : null,
      icon: values.icon || null,
      menu_type: menuType,
      is_visible: !values.hidden,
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
    refresh();
  };

  const deleteRecord = async (record: AdminRecord) => {
    if (record.id === undefined) return;
    try {
      await adminRequest(`${endpoint}/${record.id}`, { method: 'DELETE' });
      message.success('已删除。');
      refresh();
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
        can('system.menu.create') && record.menu_type !== 'link' && (
          <Button
            key="add"
            type="link"
            size="small"
            onClick={() => setEditor({ parentId: record.id })}
          >
            新增子菜单
          </Button>
        ),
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
      expandable={{
        expandedRowKeys: expanded,
        onExpandedRowsChange: (keys) => setExpanded([...keys]),
      }}
      toolBarRender={() => [
        <Button
          key="expand"
          disabled={!expandableIds.length}
          onClick={() =>
            setExpanded(
              expandableIds.every((k) => expanded.includes(k))
                ? []
                : expandableIds,
            )
          }
        >
          {expandableIds.length &&
          expandableIds.every((k) => expanded.includes(k))
            ? '收起全部'
            : '展开全部'}
        </Button>,
        can('system.menu.create') && (
          <Button key="create" type="primary" onClick={() => setEditor({})}>
            新增菜单
          </Button>
        ),
      ]}
    >
      <AdminEditorDrawer
        loading={!menuRecords}
        width={800}
        compact
        confirmText="确认"
        formKey={String(editor?.record?.id ?? 'new')}
        open={Boolean(editor)}
        title={editor?.record ? '编辑菜单' : '新增菜单'}
        initialValues={{
          status: 'active',
          menu_type: 'menu',
          sort_order: 0,
          parent_id: editor?.parentId,
          ...editor?.record,
          hidden: editor?.record?.is_visible === false,
          target: editor?.record?.target ?? '_blank',
        }}
        onClose={() => setEditor(undefined)}
        onSave={saveEditor}
      >
        <MenuFields
          record={editor?.record}
          records={menuRecords ?? []}
          codes={codes}
        />
      </AdminEditorDrawer>
    </AdminTable>
  );
}
