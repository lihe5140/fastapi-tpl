import {
  type ActionType,
  ModalForm,
  ProFormText,
  type ProColumns,
  ProTable,
} from '@ant-design/pro-components';
import { useLocation } from '@umijs/max';
import {
  Button,
  Form,
  Input,
  InputNumber,
  Modal,
  message,
  Popconfirm,
  Select,
  Space,
  Switch,
  Tabs,
  Tree,
} from 'antd';
import type { DataNode } from 'antd/es/tree';
import React, {
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import { pageContainerAffixProps } from '@/utils/pageContainer';
import './Admin.css';

type AdminRecord = {
  id?: number | string;
  code?: string;
  path?: string;
  parent_id?: number | null;
  children?: AdminRecord[];
  [key: string]: unknown;
};

type PageData = {
  items: AdminRecord[];
  total: number;
};

type PolicyRecord = {
  ptype: string;
  values: string[];
};

type PermissionResource = {
  method: string;
  path: string;
  name: string;
};

type ModuleConfig = {
  title: string;
  endpoint: string;
  paginated?: boolean;
  searchable?: boolean;
  columns: ProColumns<AdminRecord>[];
};

type EditorState = {
  type: 'account' | 'role' | 'menu';
  record?: AdminRecord;
};

const modules: Record<string, ModuleConfig> = {
  '/admin/accounts': {
    title: '管理员账号',
    endpoint: '/api/v1/admin/accounts',
    paginated: true,
    columns: [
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
    ],
  },
  '/admin/roles': {
    title: '角色管理',
    endpoint: '/api/v1/admin/roles',
    columns: [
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
    ],
  },
  '/admin/menus': {
    title: '菜单管理',
    endpoint: '/api/v1/admin/menus',
    columns: [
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
    ],
  },
  '/admin/policy-resources': {
    title: 'API 权限资源',
    endpoint: '/api/v1/admin/policy-resources',
    columns: [
      {
        title: '请求方法',
        dataIndex: 'method',
        valueEnum: {
          GET: 'GET',
          POST: 'POST',
          PUT: 'PUT',
          PATCH: 'PATCH',
          DELETE: 'DELETE',
        },
      },
      { title: '接口路径', dataIndex: 'path', copyable: true },
      { title: '资源说明', dataIndex: 'name' },
    ],
  },
  '/admin/policies': {
    title: 'Casbin 策略',
    endpoint: '/api/v1/admin/policies',
    columns: [
      {
        title: '策略类型',
        dataIndex: 'ptype',
        valueEnum: {
          p: { text: '权限策略', status: 'Processing' },
          g: { text: '角色继承', status: 'Success' },
        },
      },
      {
        title: '策略内容',
        dataIndex: 'values',
        search: false,
        render: (_, record) => {
          const values = record.values;
          return Array.isArray(values) ? values.join('  ·  ') : '—';
        },
      },
    ],
  },
  '/admin/logs/login': {
    title: '登录日志',
    endpoint: '/api/v1/admin/logs/login',
    paginated: true,
    searchable: true,
    columns: [
      { title: '账号', dataIndex: 'username', search: false },
      {
        title: '账号类型',
        dataIndex: 'account_type',
        valueEnum: { admin: '管理员', user: '用户' },
      },
      { title: '账号 ID', dataIndex: 'account_id', valueType: 'digit' },
      { title: '登录方式', dataIndex: 'login_type', search: false },
      { title: '事件', dataIndex: 'event_type', search: false },
      {
        title: '结果',
        dataIndex: 'status',
        search: false,
        valueEnum: {
          success: { text: '成功', status: 'Success' },
          failure: { text: '失败', status: 'Error' },
        },
      },
      { title: 'IP 地址', dataIndex: 'ip', search: false },
      {
        title: '时间',
        dataIndex: 'created_at',
        valueType: 'dateTime',
        search: false,
      },
    ],
  },
  '/admin/logs/operation': {
    title: '操作日志',
    endpoint: '/api/v1/admin/logs/operation',
    paginated: true,
    searchable: true,
    columns: [
      { title: '操作人', dataIndex: 'username', search: false },
      {
        title: '账号类型',
        dataIndex: 'account_type',
        valueEnum: { admin: '管理员', user: '用户' },
      },
      { title: '账号 ID', dataIndex: 'account_id', valueType: 'digit' },
      { title: '模块', dataIndex: 'module' },
      { title: '操作', dataIndex: 'operation', search: false },
      { title: '说明', dataIndex: 'description', search: false },
      { title: '请求路径', dataIndex: 'request_path', search: false },
      {
        title: '结果',
        dataIndex: 'result',
        search: false,
        valueEnum: {
          success: { text: '成功', status: 'Success' },
          failure: { text: '失败', status: 'Error' },
        },
      },
      {
        title: '时间',
        dataIndex: 'created_at',
        valueType: 'dateTime',
        search: false,
      },
    ],
  },
};

function textValue(value: unknown): string {
  return typeof value === 'string' ? value : '';
}

function flattenMenus(items: AdminRecord[]): AdminRecord[] {
  return items.flatMap((item) => [item, ...flattenMenus(item.children ?? [])]);
}

function toMenuTree(items: AdminRecord[]): DataNode[] {
  return items.map((item) => ({
    key: String(item.code ?? ''),
    title: String(item.name ?? item.code ?? ''),
    children: toMenuTree(item.children ?? []),
  }));
}

function permissionKey(method: string, path: string): string {
  return JSON.stringify([method, path]);
}

const compactSearchQuery = '(max-width: 767px), (max-height: 620px)';

function subscribeToCompactSearch(onChange: () => void) {
  const media = window.matchMedia(compactSearchQuery);
  media.addEventListener('change', onChange);
  return () => media.removeEventListener('change', onChange);
}

const Admin: React.FC = () => {
  const { pathname } = useLocation();
  const compactSearch = useSyncExternalStore(
    subscribeToCompactSearch,
    () => window.matchMedia(compactSearchQuery).matches,
    () => false,
  );
  const config = modules[pathname];
  const actionRef = useRef<ActionType | undefined>(undefined);
  const [editor, setEditor] = useState<EditorState>();
  const [authorizingRole, setAuthorizingRole] = useState<AdminRecord>();
  const [menuRecords, setMenuRecords] = useState<AdminRecord[]>([]);
  const columns = useMemo(() => config?.columns ?? [], [config]);

  const saveEditor = async (values: Record<string, unknown>) => {
    if (!editor) return;
    try {
      if (editor.type === 'account') {
        await adminRequest('/api/v1/admin/accounts', {
          method: 'POST',
          data: {
            username: values.username,
            password: values.password,
            email: values.email || null,
            mobile: values.mobile || null,
          },
        });
        message.success('管理员账号已创建。');
      } else if (editor.type === 'role') {
        const roleId = editor.record?.id;
        if (roleId === undefined) {
          await adminRequest('/api/v1/admin/roles', {
            method: 'POST',
            data: { name: values.name, code: values.code },
          });
          message.success('角色已创建。');
        } else {
          await adminRequest(`/api/v1/admin/roles/${roleId}`, {
            method: 'PATCH',
            data: { name: values.name, status: values.status },
          });
          message.success('角色信息已更新。');
        }
      } else {
        const menuType = String(values.menu_type ?? 'menu');
        const body = {
          code: values.code,
          name: values.name,
          parent_id: values.parent_id ? Number(values.parent_id) : null,
          path: menuType === 'menu' ? values.path || null : null,
          icon: values.icon || null,
          menu_type: menuType,
          is_visible: values.is_visible !== false,
          external_url:
            menuType === 'link' ? values.external_url || null : null,
          target: menuType === 'link' ? values.target || '_blank' : null,
          hide_children_in_menu: values.hide_children_in_menu === true,
          flat_menu: values.flat_menu === true,
          hide_in_breadcrumb: values.hide_in_breadcrumb === true,
          sort_order: Number(values.sort_order ?? 0),
          status: values.status ?? 'active',
        };
        const menuId = editor.record?.id;
        if (menuId === undefined) {
          await adminRequest('/api/v1/admin/menus', {
            method: 'POST',
            data: body,
          });
          message.success('菜单已创建。');
        } else {
          await adminRequest(`/api/v1/admin/menus/${menuId}`, {
            method: 'PATCH',
            data: body,
          });
          message.success('菜单信息已更新。');
        }
      }
      setEditor(undefined);
      void actionRef.current?.reload();
    } catch (error) {
      message.error(backendError(error));
    }
  };

  const updateStatus = async (
    kind: 'account' | 'role',
    record: AdminRecord,
  ) => {
    const id = record.id;
    if (id === undefined) return;
    const nextStatus = record.status === 'active' ? 'disabled' : 'active';
    try {
      const url =
        kind === 'account'
          ? `/api/v1/admin/accounts/${id}/status`
          : `/api/v1/admin/roles/${id}`;
      await adminRequest(url, {
        method: 'PATCH',
        data: { status: nextStatus },
      });
      message.success(nextStatus === 'active' ? '已启用。' : '已停用。');
      void actionRef.current?.reload();
    } catch (error) {
      message.error(backendError(error));
    }
  };

  const deleteRecord = async (
    kind: 'account' | 'role' | 'menu',
    record: AdminRecord,
  ) => {
    if (record.id === undefined) return;
    const root =
      kind === 'account'
        ? '/api/v1/admin/accounts'
        : kind === 'role'
          ? '/api/v1/admin/roles'
          : '/api/v1/admin/menus';
    try {
      await adminRequest(`${root}/${record.id}`, { method: 'DELETE' });
      message.success('已删除。');
      void actionRef.current?.reload();
    } catch (error) {
      message.error(backendError(error));
    }
  };

  const actionColumn: ProColumns<AdminRecord> | undefined =
    pathname === '/admin/accounts' ||
    pathname === '/admin/roles' ||
    pathname === '/admin/menus'
      ? {
          title: '操作',
          valueType: 'option',
          fixed: 'right',
          render: (_, record) => {
            if (pathname === '/admin/accounts') {
              return [
                <Popconfirm
                  key="sessions"
                  title={`撤销 ${String(record.username)} 在所有设备上的会话？`}
                  onConfirm={async () => {
                    try {
                      await adminRequest(
                        `/api/v1/admin/accounts/${record.id}/sessions`,
                        { method: 'DELETE' },
                      );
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
                <ModalForm<{ new_password: string }>
                  key="password"
                  title={`重置 ${String(record.username)} 的密码`}
                  trigger={
                    <Button type="link" size="small">
                      重置密码
                    </Button>
                  }
                  modalProps={{ destroyOnHidden: true }}
                  onFinish={async (data) => {
                    try {
                      await adminRequest(
                        `/api/v1/admin/accounts/${record.id}/reset-password`,
                        { method: 'POST', data },
                      );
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
                </ModalForm>,
                <Popconfirm
                  key="status"
                  title={`确定${record.status === 'active' ? '停用' : '启用'}账号 ${String(record.username)}？`}
                  onConfirm={() => void updateStatus('account', record)}
                >
                  <Button type="link" size="small">
                    {record.status === 'active' ? '停用' : '启用'}
                  </Button>
                </Popconfirm>,
                <Popconfirm
                  key="delete"
                  title={`确定删除账号 ${String(record.username)}？`}
                  onConfirm={() => void deleteRecord('account', record)}
                >
                  <Button type="link" danger size="small">
                    删除
                  </Button>
                </Popconfirm>,
              ];
            }
            if (pathname === '/admin/roles') {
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
                  onClick={() => setEditor({ type: 'role', record })}
                >
                  编辑
                </Button>,
                <Popconfirm
                  key="status"
                  title={`确定${record.status === 'active' ? '停用' : '启用'}角色 ${String(record.name)}？`}
                  onConfirm={() => void updateStatus('role', record)}
                >
                  <Button
                    type="link"
                    size="small"
                    disabled={
                      record.code === 'super_admin' &&
                      record.status === 'active'
                    }
                  >
                    {record.status === 'active' ? '停用' : '启用'}
                  </Button>
                </Popconfirm>,
                <Popconfirm
                  key="delete"
                  title={`确定删除角色 ${String(record.name)}？`}
                  onConfirm={() => void deleteRecord('role', record)}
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
            }
            return [
              <Button
                key="edit"
                type="link"
                size="small"
                onClick={() => setEditor({ type: 'menu', record })}
              >
                编辑
              </Button>,
              <Popconfirm
                key="delete"
                title={`确定删除菜单 ${String(record.name)}？`}
                onConfirm={() => void deleteRecord('menu', record)}
              >
                <Button type="link" danger size="small">
                  删除
                </Button>
              </Popconfirm>,
            ];
          },
        }
      : undefined;

  const toolBarRender = () => {
    if (pathname === '/admin/accounts') {
      return [
        <Button
          key="create"
          type="primary"
          onClick={() => setEditor({ type: 'account' })}
        >
          新建账号
        </Button>,
      ];
    }
    if (pathname === '/admin/roles') {
      return [
        <Button
          key="create"
          type="primary"
          onClick={() => setEditor({ type: 'role' })}
        >
          新建角色
        </Button>,
      ];
    }
    if (pathname === '/admin/menus') {
      return [
        <Button
          key="create"
          type="primary"
          onClick={() => setEditor({ type: 'menu' })}
        >
          新建菜单
        </Button>,
      ];
    }
    return [];
  };

  if (!config) {
    return (
      <AdminPageContainer
        title="管理模块"
        fixedHeader
        affixProps={pageContainerAffixProps}
      >
        未找到对应的管理模块。
      </AdminPageContainer>
    );
  }

  const editorTitle = editor
    ? editor.type === 'account'
      ? '新建管理员账号'
      : editor.type === 'role'
        ? editor.record
          ? '编辑角色'
          : '新建角色'
        : editor.record
          ? '编辑菜单'
          : '新建菜单'
    : '';

  return (
    <AdminPageContainer className="admin-table-page" title={false}>
      <ProTable<AdminRecord>
        actionRef={actionRef}
        className="admin-table"
        cardProps={{ className: 'admin-table-card' }}
        tableClassName="admin-table-data"
        columns={actionColumn ? [...columns, actionColumn] : columns}
        rowKey={(record) =>
          String(record.id ?? record.code ?? record.path ?? record.username)
        }
        search={
          config.searchable
            ? compactSearch
              ? { filterType: 'light' }
              : { labelWidth: 88, defaultCollapsed: false }
            : false
        }
        pagination={config.paginated ? { defaultPageSize: 20 } : false}
        request={async (params) => {
          const query: Record<string, string | number> = {};
          if (config.paginated) {
            query.page = Number(params.current ?? 1);
            query.page_size = Number(params.pageSize ?? 20);
          }
          for (const field of ['account_type', 'account_id', 'module']) {
            const value = params[field];
            if (typeof value === 'string' || typeof value === 'number') {
              query[field] = value;
            }
          }

          try {
            const result = await getAdminModuleData<AdminRecord[] | PageData>(
              config.endpoint,
              query,
            );
            const records = Array.isArray(result) ? result : result.items;
            if (pathname === '/admin/menus') setMenuRecords(records);
            return Array.isArray(result)
              ? { data: result, success: true, total: result.length }
              : { data: result.items, success: true, total: result.total };
          } catch (error) {
            message.error(backendError(error));
            return { data: [], success: false, total: 0 };
          }
        }}
        headerTitle={config.title}
        toolBarRender={toolBarRender}
        options={{ density: true, setting: true }}
        cardBordered
        bordered={false}
        scroll={{ x: 'max-content', y: '100%' }}
        expandable={pathname === '/admin/menus' ? {} : undefined}
      />

      <Modal
        open={Boolean(editor)}
        title={editorTitle}
        footer={null}
        destroyOnHidden
        styles={{ body: { maxHeight: '75vh', overflowY: 'auto' } }}
        onCancel={() => setEditor(undefined)}
      >
        {editor && (
          <Form
            key={`${editor.type}-${String(editor.record?.id ?? 'new')}`}
            layout="vertical"
            initialValues={
              editor.record ?? {
                status: 'active',
                menu_type: 'menu',
                is_visible: true,
                target: '_blank',
                sort_order: 0,
              }
            }
            onFinish={saveEditor}
          >
            {editor.type === 'account' && (
              <>
                <Form.Item
                  label="账号"
                  name="username"
                  rules={[
                    { required: true, message: '请输入账号。' },
                    { max: 64 },
                  ]}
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
                <Form.Item
                  label="邮箱"
                  name="email"
                  rules={[{ type: 'email' }]}
                >
                  <Input />
                </Form.Item>
                <Form.Item label="手机号" name="mobile">
                  <Input />
                </Form.Item>
              </>
            )}
            {editor.type === 'role' && (
              <>
                <Form.Item
                  label="角色名称"
                  name="name"
                  rules={[
                    { required: true, message: '请输入角色名称。' },
                    { max: 64 },
                  ]}
                >
                  <Input />
                </Form.Item>
                {editor.record ? (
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
                {editor.record && (
                  <Form.Item
                    label="状态"
                    name="status"
                    rules={[{ required: true }]}
                  >
                    <Select
                      disabled={editor.record.code === 'super_admin'}
                      options={[
                        { label: '启用', value: 'active' },
                        { label: '停用', value: 'disabled' },
                      ]}
                    />
                  </Form.Item>
                )}
              </>
            )}
            {editor.type === 'menu' && (
              <>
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
                  <Input />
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
                      .filter((item) => item.id !== editor.record?.id)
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
                <Form.Item
                  label="状态"
                  name="status"
                  rules={[{ required: true }]}
                >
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
                <Form.Item
                  label="平铺子菜单"
                  name="flat_menu"
                  valuePropName="checked"
                >
                  <Switch checkedChildren="是" unCheckedChildren="否" />
                </Form.Item>
                <Form.Item
                  label="面包屑中隐藏"
                  name="hide_in_breadcrumb"
                  valuePropName="checked"
                >
                  <Switch checkedChildren="是" unCheckedChildren="否" />
                </Form.Item>
              </>
            )}
            <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
              <Space>
                <Button onClick={() => setEditor(undefined)}>取消</Button>
                <Button type="primary" htmlType="submit">
                  保存
                </Button>
              </Space>
            </Form.Item>
          </Form>
        )}
      </Modal>

      <RoleAuthorizationDrawer
        role={authorizingRole}
        onClose={() => setAuthorizingRole(undefined)}
      />
    </AdminPageContainer>
  );
};

type RoleAuthorizationDrawerProps = {
  role?: AdminRecord;
  onClose: () => void;
};

const RoleAuthorizationDrawer: React.FC<RoleAuthorizationDrawerProps> = ({
  role,
  onClose,
}) => {
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [accounts, setAccounts] = useState<AdminRecord[]>([]);
  const [menus, setMenus] = useState<AdminRecord[]>([]);
  const [resources, setResources] = useState<PermissionResource[]>([]);
  const [adminIds, setAdminIds] = useState<number[]>([]);
  const [menuCodes, setMenuCodes] = useState<string[]>([]);
  const [permissionKeys, setPermissionKeys] = useState<string[]>([]);
  const roleCode = textValue(role?.code);
  const isSuperAdmin = roleCode === 'super_admin';
  const isDisabled = role?.status !== 'active';

  useEffect(() => {
    if (!role?.id) return;
    let cancelled = false;
    const loadAccounts = async () => {
      const all: AdminRecord[] = [];
      let page = 1;
      let total = 0;
      do {
        const result = await getAdminModuleData<PageData>(
          '/api/v1/admin/accounts',
          { page, page_size: 100 },
        );
        all.push(...result.items);
        total = result.total;
        page += 1;
      } while (all.length < total);
      return all;
    };
    const load = async () => {
      setLoading(true);
      try {
        const [allAccounts, allMenus, policies, menuGrants, allResources] =
          await Promise.all([
            loadAccounts(),
            getAdminModuleData<AdminRecord[]>('/api/v1/admin/menus'),
            getAdminModuleData<PolicyRecord[]>('/api/v1/admin/policies'),
            getAdminModuleData<{ menu_codes: string[] }>(
              `/api/v1/admin/roles/${role.id}/menus`,
            ),
            getAdminModuleData<PermissionResource[]>(
              '/api/v1/admin/policy-resources',
            ),
          ]);
        if (cancelled) return;
        setAccounts(allAccounts);
        setMenus(allMenus);
        setResources(allResources);
        setAdminIds(
          policies
            .filter(
              (policy) => policy.ptype === 'g' && policy.values[1] === roleCode,
            )
            .map((policy) => Number(policy.values[0]))
            .filter(Number.isFinite),
        );
        setMenuCodes(menuGrants.menu_codes);
        setPermissionKeys(
          policies
            .filter(
              (policy) =>
                policy.ptype === 'p' &&
                policy.values[0] === roleCode &&
                policy.values[2] !== 'MENU',
            )
            .map((policy) => permissionKey(policy.values[2], policy.values[1])),
        );
      } catch (error) {
        if (!cancelled) message.error(backendError(error));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [role?.id, roleCode]);

  const saveBindings = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      await adminRequest(`/api/v1/admin/roles/${role.id}/bindings`, {
        method: 'PUT',
        data: { admin_ids: adminIds },
      });
      message.success('角色成员已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  const savePermissions = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      const permissions = permissionKeys.map((key) => {
        const [method, path] = JSON.parse(key) as [string, string];
        return { method, path };
      });
      await adminRequest(`/api/v1/admin/roles/${role.id}/permissions`, {
        method: 'PUT',
        data: { permissions },
      });
      message.success('API 权限已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  const saveMenus = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      await adminRequest(`/api/v1/admin/roles/${role.id}/menus`, {
        method: 'PUT',
        data: { menu_codes: menuCodes },
      });
      message.success('菜单权限已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={Boolean(role)}
      title={`角色授权：${String(role?.name ?? '')}`}
      footer={null}
      width={760}
      destroyOnHidden
      onCancel={onClose}
    >
      {role && (
        <Tabs
          items={[
            {
              key: 'members',
              label: '管理员成员',
              children: (
                <>
                  <Form layout="vertical">
                    <Form.Item label="选择该角色的管理员账号">
                      <Select
                        mode="multiple"
                        showSearch
                        optionFilterProp="label"
                        loading={loading}
                        disabled={loading || isDisabled}
                        value={adminIds}
                        onChange={(values: number[]) => setAdminIds(values)}
                        options={accounts.map((account) => ({
                          label: `${String(account.username)}${account.status === 'disabled' ? '（已停用）' : ''}`,
                          value: Number(account.id),
                          disabled: account.status !== 'active',
                        }))}
                      />
                    </Form.Item>
                  </Form>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled}
                    onClick={() => void saveBindings()}
                  >
                    保存成员
                  </Button>
                </>
              ),
            },
            {
              key: 'apis',
              label: 'API 权限',
              disabled: isSuperAdmin,
              children: (
                <>
                  {isSuperAdmin && <p>超级管理员内置策略不可修改。</p>}
                  <Form layout="vertical">
                    <Form.Item label="允许访问的 API（按请求方法和路径区分）">
                      <Select
                        mode="multiple"
                        showSearch
                        optionFilterProp="label"
                        loading={loading}
                        disabled={loading || isDisabled || isSuperAdmin}
                        value={permissionKeys}
                        onChange={(values: string[]) =>
                          setPermissionKeys(values)
                        }
                        options={resources.map((resource) => ({
                          label: `${resource.method} ${resource.path} · ${resource.name}`,
                          value: permissionKey(resource.method, resource.path),
                        }))}
                      />
                    </Form.Item>
                  </Form>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled || isSuperAdmin}
                    onClick={() => void savePermissions()}
                  >
                    保存 API 权限
                  </Button>
                </>
              ),
            },
            {
              key: 'menus',
              label: '菜单权限',
              disabled: isSuperAdmin,
              children: (
                <>
                  {isSuperAdmin && <p>超级管理员内置菜单授权不可修改。</p>}
                  <div
                    style={{
                      maxHeight: 420,
                      overflow: 'auto',
                      marginBottom: 16,
                    }}
                  >
                    <Tree
                      checkable
                      defaultExpandAll
                      disabled={loading || isDisabled || isSuperAdmin}
                      checkedKeys={menuCodes}
                      treeData={toMenuTree(menus)}
                      onCheck={(checked) => {
                        setMenuCodes(
                          Array.isArray(checked)
                            ? checked.map(String)
                            : checked.checked.map(String),
                        );
                      }}
                    />
                  </div>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled || isSuperAdmin}
                    onClick={() => void saveMenus()}
                  >
                    保存菜单权限
                  </Button>
                </>
              ),
            },
          ]}
        />
      )}
    </Modal>
  );
};

export default Admin;
