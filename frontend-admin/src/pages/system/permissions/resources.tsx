import type { ProColumns } from '@ant-design/pro-components';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';

const columns: ProColumns<AdminRecord>[] = [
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
];

export default function ApiResources() {
  return (
    <AdminTable
      endpoint="/api/v1/admin/policy-resources"
      headerTitle="API 权限资源"
      columns={columns}
      rowKey={(record) => JSON.stringify([record.method, record.path])}
    />
  );
}
