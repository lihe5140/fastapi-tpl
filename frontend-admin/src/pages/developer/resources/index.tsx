import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Button, Modal, message, Popconfirm } from 'antd';
import { useRef, useState } from 'react';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import { moduleName } from './permissions';

const endpoint = '/api/v1/admin/policy-resources';
const columns: ProColumns<AdminRecord>[] = [
  {
    title: '关键词',
    dataIndex: 'keyword',
    hideInTable: true,
    fieldProps: { placeholder: '名称、编码或路径' },
  },
  {
    title: '模块',
    dataIndex: 'module',
    fieldProps: { placeholder: '模块编码，如 system' },
    renderText: (value: string) => moduleName(value),
  },
  { title: '分组', dataIndex: 'group_name' },
  { title: '资源名称', dataIndex: 'name', search: false },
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
  { title: '接口路径', dataIndex: 'path', copyable: true, search: false },
  { title: '资源编码', dataIndex: 'code', copyable: true, search: false },
  {
    title: '状态',
    dataIndex: 'status',
    initialValue: 'active',
    valueEnum: {
      active: { text: '正常', status: 'Success' },
      inactive: { text: '已失效', status: 'Default' },
      all: '全部',
    },
  },
];

export default function ApiResources() {
  const { can } = usePermissions();
  const actionRef = useRef<ActionType>(undefined);
  const [syncing, setSyncing] = useState(false);
  const sync = async () => {
    setSyncing(true);
    try {
      const result = await adminRequest<{
        created: number;
        updated: number;
        retired: number;
        revoked: number;
      }>(`${endpoint}/sync`, { method: 'POST' });
      message.success(
        `新增 ${result.created}，更新 ${result.updated}，失效 ${result.retired}，撤销授权 ${result.revoked} 条。`,
      );
      void actionRef.current?.reload(true);
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSyncing(false);
    }
  };
  const showRoles = async (row: AdminRecord) => {
    try {
      const roles = await getAdminModuleData<string[]>(
        `${endpoint}/${row.id}/roles`,
      );
      Modal.info({
        title: `${row.name} · 关联角色编码`,
        content: roles.join('、') || '暂无关联角色',
      });
    } catch (error) {
      message.error(backendError(error));
    }
  };
  return (
    <AdminTable
      endpoint={endpoint}
      paginated
      pageSizeOptions={[20, 50, 100]}
      actionRef={actionRef}
      headerTitle="API 权限资源"
      filters={['keyword', 'method', 'module', 'group_name', 'status']}
      columns={[
        ...columns,
        {
          title: '操作',
          valueType: 'option',
          fixed: 'right',
          render: (_, row) =>
            can('system.policy.resource_roles') && (
              <Button
                type="link"
                size="small"
                disabled={row.status !== 'active'}
                onClick={() => void showRoles(row)}
              >
                关联角色
              </Button>
            ),
        },
      ]}
      toolBarRender={() => [
        can('system.policy.sync') && (
          <Popconfirm
            key="sync"
            title="同步当前服务的 API 资源？"
            description="已移除或变更接口的旧授权将被撤销。"
            onConfirm={sync}
          >
            <Button type="primary" loading={syncing}>
              同步资源
            </Button>
          </Popconfirm>
        ),
      ]}
    />
  );
}
