import { Alert, Button, Drawer, Table, Tag } from 'antd';
import { useEffect, useState } from 'react';
import type { AdminPageData, AdminRecord } from '@/components/AdminTable';
import { TableSkeleton } from '@/components/Skeleton';
import { backendError, getAdminModuleData } from '@/services/backend';

export default function Members({
  row,
  close,
}: {
  row: AdminRecord;
  close: () => void;
}) {
  const [attempt, setAttempt] = useState(0);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<AdminPageData>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    getAdminModuleData<AdminPageData>('/api/v1/admin/accounts', {
      department_id: Number(row.id),
      page,
      page_size: 10,
    })
      .then((data) => {
        if (active) {
          setResult(data);
          setLoading(false);
        }
      })
      .catch((e) => {
        if (active) setError(backendError(e));
      });
    return () => {
      active = false;
    };
  }, [row.id, page, attempt]);
  return (
    <Drawer
      open
      onClose={close}
      title={`${row.name} · 直接成员`}
      size="min(600px,100vw)"
    >
      {error ? (
        <Alert
          type="error"
          title={error}
          action={
            <Button onClick={() => setAttempt((n) => n + 1)}>重试</Button>
          }
        />
      ) : (
        <Table<AdminRecord>
          rowKey="id"
          size="middle"
          loading={!!result && loading}
          locale={!result ? { emptyText: <TableSkeleton /> } : undefined}
          dataSource={result?.items}
          pagination={{
            current: page,
            pageSize: 10,
            total: result?.total,
            hideOnSinglePage: true,
            showSizeChanger: false,
            onChange: setPage,
          }}
          columns={[
            { title: '管理员账号', dataIndex: 'username' },
            { title: '所属角色', dataIndex: 'role_name' },
            {
              title: '账号状态',
              dataIndex: 'status',
              render: (value) =>
                value === 'active' ? (
                  <Tag color="success">已启用</Tag>
                ) : (
                  <Tag>已停用</Tag>
                ),
            },
          ]}
        />
      )}
    </Drawer>
  );
}
