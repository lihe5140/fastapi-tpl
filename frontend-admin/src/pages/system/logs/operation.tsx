import type { ProColumns } from '@ant-design/pro-components';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';

const columns: ProColumns<AdminRecord>[] = [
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
];

export default function OperationLogs() {
  return (
    <AdminTable
      endpoint="/api/v1/admin/logs/operation"
      headerTitle="操作日志"
      columns={columns}
      filters={['account_type', 'account_id', 'module']}
      paginated
    />
  );
}
