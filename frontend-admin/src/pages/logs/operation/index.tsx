import type { ProColumns } from '@ant-design/pro-components';
import {
  Alert,
  Button,
  Descriptions,
  Divider,
  Drawer,
  Table,
  Typography,
} from 'antd';
import dayjs from 'dayjs';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import { useAsyncEditor } from '@/hooks/useAsyncEditor';
import { usePermissions } from '@/hooks/usePermissions';
import { getAdminModuleData } from '@/services/backend';

const endpoint = '/api/v1/admin/logs/operation';
type Fields = Record<string, unknown>;
type Payload = {
  request_body: Fields | null;
  changes: { before?: Fields; after?: Fields; _truncated?: boolean } | null;
};
type Detail = { log?: AdminRecord; payload?: Payload };
const accounts: Record<string, string> = {
  admin: '管理员',
  user: '用户',
  system: '系统',
};
const columns: ProColumns<AdminRecord>[] = [
  { title: '操作人', dataIndex: 'username', search: false },
  {
    title: '账号类型',
    dataIndex: 'account_type',
    valueEnum: accounts,
  },
  { title: '账号 ID', dataIndex: 'account_id', valueType: 'digit' },
  { title: '模块', dataIndex: 'module' },
  { title: '动作', dataIndex: 'operation', search: false },
  { title: '说明', dataIndex: 'description', search: false },
  { title: '请求 ID', dataIndex: 'request_id', hideInTable: true },
  { title: '业务标识', dataIndex: 'business_id', hideInTable: true },
  { title: '方法', dataIndex: 'request_method', search: false },
  {
    title: '请求路径',
    dataIndex: 'request_path',
    search: false,
    ellipsis: true,
    width: 280,
  },
  { title: '来源 IP', dataIndex: 'ip', search: false },
  { title: '耗时 (ms)', dataIndex: 'duration_ms', search: false },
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

function JsonBlock({ data }: { data?: unknown }) {
  if (!data) return <Typography.Text type="secondary">未记录</Typography.Text>;
  const text = JSON.stringify(data, null, 2);
  return (
    <Typography.Paragraph copyable={{ text }}>
      <pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
        {text}
      </pre>
    </Typography.Paragraph>
  );
}

const contactLabels = { mobile: '手机号', phone: '联系电话', email: '邮箱' };

function TargetContacts({ data }: { data: Payload }) {
  const before = data.changes?.before;
  const after = data.changes?.after;
  const items = Object.entries(contactLabels).flatMap(([key, label]) => {
    const value = after && key in after ? after[key] : data.request_body?.[key];
    const old = before?.[key];
    if (!value && !old) return [];
    return [
      {
        key,
        label,
        children: (
          <span style={{ overflowWrap: 'anywhere' }}>
            {old ? <>{String(old)} → </> : null}
            {value ? String(value) : '已清空'}
          </span>
        ),
      },
    ];
  });
  if (!items.length) return null;
  return (
    <>
      <Divider>操作对象联系方式</Divider>
      <Descriptions bordered size="small" column={1} items={items} />
    </>
  );
}

function Changes({ changes }: { changes: Payload['changes'] }) {
  if (changes?._truncated)
    return <Alert type="info" title="变更内容超过记录上限，已截断" />;
  const { before = {}, after = {} } = changes ?? {};
  const fields = Array.from(
    new Set([...Object.keys(before), ...Object.keys(after)]),
  );
  if (!fields.length)
    return <Typography.Text type="secondary">无可展示的变更</Typography.Text>;
  const cell = (value: unknown) =>
    value === undefined ? (
      '—'
    ) : (
      <span style={{ overflowWrap: 'anywhere' }}>
        {typeof value === 'string' && value !== ''
          ? value
          : JSON.stringify(value)}
      </span>
    );
  return (
    <Table
      size="small"
      tableLayout="fixed"
      pagination={false}
      rowKey="field"
      dataSource={fields.map((field) => ({
        field,
        label: contactLabels[field as keyof typeof contactLabels] ?? field,
        old: before[field],
        current: after[field],
      }))}
      columns={[
        { title: '字段', dataIndex: 'label', width: '25%' },
        { title: '修改前', dataIndex: 'old', render: cell },
        { title: '修改后', dataIndex: 'current', render: cell },
      ]}
    />
  );
}

function Metadata({ log }: { log: AdminRecord }) {
  const fields = [
    ['操作人', log.username],
    ['账号类型', accounts[String(log.account_type)] ?? log.account_type],
    ['账号 ID', log.account_id],
    ['时间', dayjs(String(log.created_at)).format('YYYY-MM-DD HH:mm:ss')],
    ['模块', log.module],
    ['业务标识', log.business_id],
    ['操作', log.operation],
    ['说明', log.description],
    ['来源 IP', log.ip],
    ['耗时', `${log.duration_ms} ms`],
    ['结果', log.result === 'success' ? '成功' : '失败'],
    ['响应状态码', log.response_status],
    ['请求 ID', log.request_id],
    ['请求', `${log.request_method} ${log.request_path}`],
    ['客户端', log.user_agent],
    ['错误信息', log.error_message],
  ] as const;
  return (
    <Descriptions
      size="small"
      bordered
      column={{ xs: 1, sm: 2 }}
      items={fields.map(([label, value]) => ({
        key: label,
        label,
        span: ['请求 ID', '请求', '客户端', '错误信息'].includes(label)
          ? 'filled'
          : 1,
        children:
          value == null ? (
            '—'
          ) : (
            <Typography.Text
              style={{ overflowWrap: 'anywhere' }}
              copyable={label === '请求 ID'}
            >
              {String(value)}
            </Typography.Text>
          ),
      }))}
    />
  );
}

export default function OperationLogs() {
  const { can } = usePermissions();
  const {
    editor,
    open,
    drawerProps: { error, onRetry, ...drawer },
  } = useAsyncEditor<Detail>();
  const detail = can('system.log.operation.detail');
  const payload = can('system.log.operation.payload');
  const show = (record: AdminRecord) => {
    const path = `${endpoint}/${record.id}`;
    open({}, async () => ({
      log: await getAdminModuleData<AdminRecord>(path),
      payload: payload
        ? await getAdminModuleData<Payload>(`${path}/payload`)
        : undefined,
    }));
  };
  return (
    <AdminTable
      endpoint={endpoint}
      headerTitle="操作日志"
      columns={
        detail
          ? [
              ...columns,
              {
                title: '操作',
                key: 'detail',
                valueType: 'option',
                fixed: 'right',
                width: 82,
                render: (_, row) => (
                  <Button type="link" size="small" onClick={() => show(row)}>
                    详情
                  </Button>
                ),
              },
            ]
          : columns
      }
      filters={[
        'account_type',
        'account_id',
        'module',
        'request_id',
        'business_id',
      ]}
      paginated
    >
      {detail && (
        <Drawer title="操作日志详情" size={780} {...drawer}>
          {error && (
            <Alert
              type="error"
              title={error}
              action={<Button onClick={onRetry}>重试</Button>}
            />
          )}
          {editor?.log && (
            <>
              <Metadata log={editor.log} />
              {payload && editor.payload && (
                <TargetContacts data={editor.payload} />
              )}
              <Divider>请求摘要</Divider>
              <JsonBlock data={editor.log.request_params} />
              {!payload && (
                <Typography.Text type="secondary">
                  查看请求载荷、联系方式和字段变更需要「查看载荷与变更」权限。
                </Typography.Text>
              )}
              {payload && editor.payload && (
                <>
                  <Divider>请求载荷</Divider>
                  {editor.payload.request_body?._truncated === true ? (
                    <Alert type="info" title="请求载荷超过记录上限，已截断" />
                  ) : (
                    <JsonBlock data={editor.payload.request_body} />
                  )}
                  <Divider>字段变更</Divider>
                  <Changes changes={editor.payload.changes} />
                </>
              )}
            </>
          )}
        </Drawer>
      )}
    </AdminTable>
  );
}
