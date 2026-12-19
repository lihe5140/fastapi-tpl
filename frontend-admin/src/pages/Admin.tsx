import {
  PageContainer,
  type ProColumns,
  ProTable,
} from '@ant-design/pro-components';
import { useLocation } from '@umijs/max';
import { message } from 'antd';
import React, { useMemo } from 'react';
import { getAdminModuleData } from '@/services/backend';

type AdminRecord = {
  id?: number | string;
  code?: string;
  path?: string;
  children?: AdminRecord[];
  [key: string]: unknown;
};

type PageData = {
  items: AdminRecord[];
  total: number;
};

type ModuleConfig = {
  title: string;
  description: string;
  endpoint: string;
  paginated?: boolean;
  searchable?: boolean;
  columns: ProColumns<AdminRecord>[];
};

const modules: Record<string, ModuleConfig> = {
  '/admin/accounts': {
    title: '管理员账号',
    description: '查看和维护后台管理员账号。',
    endpoint: '/api/v1/admin/accounts',
    paginated: true,
    columns: [
      {
        title: '账号',
        dataIndex: 'username',
        copyable: true,
      },
      {
        title: '邮箱',
        dataIndex: 'email',
        search: false,
      },
      {
        title: '手机号',
        dataIndex: 'mobile',
        search: false,
      },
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
    description: '查看系统角色及其状态。',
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
    description: '查看菜单树及其绑定的前端静态路由。',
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
    description: '查看系统中可分配给角色的 API 权限资源。',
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
    description: '查看当前保存的权限规则和角色继承关系。',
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
    description: '按时间倒序查看管理员和用户登录事件。',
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
      {
        title: '账号 ID',
        dataIndex: 'account_id',
        valueType: 'digit',
      },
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
    description: '按时间倒序查看后台操作审计记录。',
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
      {
        title: '账号 ID',
        dataIndex: 'account_id',
        valueType: 'digit',
      },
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

const Admin: React.FC = () => {
  const { pathname } = useLocation();
  const config = modules[pathname];
  const columns = useMemo(() => config?.columns ?? [], [config]);

  if (!config) {
    return (
      <PageContainer title="管理模块">未找到对应的管理模块。</PageContainer>
    );
  }

  return (
    <PageContainer content={config.description}>
      <ProTable<AdminRecord>
        columns={columns}
        rowKey={(record) =>
          String(record.id ?? record.code ?? record.path ?? record.username)
        }
        search={
          config.searchable
            ? { labelWidth: 88, defaultCollapsed: false }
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
            return Array.isArray(result)
              ? { data: result, success: true, total: result.length }
              : { data: result.items, success: true, total: result.total };
          } catch (error) {
            const detail = (
              error as { response?: { data?: { detail?: string } } }
            ).response?.data?.detail;
            message.error(detail || '读取数据失败，请稍后重试。');
            return { data: [], success: false, total: 0 };
          }
        }}
        headerTitle={config.title}
        options={{ density: true, setting: true }}
        cardBordered
        bordered={false}
        scroll={{ x: 'max-content' }}
        expandable={pathname === '/admin/menus' ? {} : undefined}
      />
    </PageContainer>
  );
};

export default Admin;
