import type { ProColumns } from '@ant-design/pro-components';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';

const columns: ProColumns<AdminRecord>[] = [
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
];

export default function LoginLogs() {
  return (
    <AdminTable
      endpoint="/api/v1/admin/logs/login"
      headerTitle="登录日志"
      columns={columns}
      filters={['account_type', 'account_id']}
      paginated
    />
  );
}
