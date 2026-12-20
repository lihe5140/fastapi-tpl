import type { ProColumns } from '@ant-design/pro-components';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';

const columns: ProColumns<AdminRecord>[] = [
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
];

export default function CasbinPolicies() {
  return (
    <AdminTable
      endpoint="/api/v1/admin/policies"
      paginated
      pageSizeOptions={[20, 50, 100]}
      filters={['ptype']}
      headerTitle="Casbin 策略"
      columns={columns}
    />
  );
}
