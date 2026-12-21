import {
  Alert,
  Button,
  Drawer,
  Empty,
  Pagination,
  Tag,
  Typography,
} from 'antd';
import { useEffect, useState } from 'react';
import { CardSkeleton } from '@/components/Skeleton';
import { backendError, getAdminModuleData } from '@/services/backend';
import { type Change, type Detail, endpoint, type Values } from '../types';

function display(value: Values[string]) {
  if (typeof value === 'boolean') return value ? '开启' : '关闭';
  if (Array.isArray(value)) return value.join('、') || '空';
  return value === '' ? '未填写' : String(value);
}

export default function History({
  group,
  close,
}: {
  group: Detail;
  close: () => void;
}) {
  const [attempt, setAttempt] = useState(0);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<{ items: Change[]; total: number }>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    let active = true;
    setResult(undefined);
    setError(undefined);
    getAdminModuleData<{ items: Change[]; total: number }>(
      `${endpoint}/history`,
      { group: group.code, page, page_size: 10 },
    )
      .then((data) => {
        if (active) setResult(data);
      })
      .catch((e) => {
        if (active) setError(backendError(e));
      });
    return () => {
      active = false;
    };
  }, [group.code, page, attempt]);
  return (
    <Drawer
      open
      title={`${group.label} · 变更记录`}
      onClose={close}
      size="min(560px,100vw)"
    >
      {error ? (
        <Alert
          type="error"
          title={error}
          action={
            <Button onClick={() => setAttempt((n) => n + 1)}>重试</Button>
          }
        />
      ) : !result ? (
        <CardSkeleton />
      ) : !result.total ? (
        <Empty description="暂无配置变更" />
      ) : (
        <>
          {result.items.map((item) => (
            <section key={item.revision} className="config-history-entry">
              <Tag color={item.operation === 'reset' ? 'orange' : 'blue'}>
                {item.operation === 'reset' ? '恢复默认' : '保存配置'}
              </Tag>
              <Typography.Text strong>{item.operator_name}</Typography.Text>
              <Typography.Text type="secondary">
                {' '}
                · {item.created_at.replace('T', ' ')} · 版本 {item.revision}
              </Typography.Text>
              {Object.entries(item.after_value).map(([key, value]) => (
                <p key={key}>
                  <strong>{group.fields[key]?.title ?? key}</strong>　
                  {display(item.before_value[key])} → {display(value)}
                </p>
              ))}
            </section>
          ))}
          <Pagination
            current={page}
            onChange={setPage}
            total={result.total}
            pageSize={10}
            showSizeChanger={false}
            hideOnSinglePage
          />
        </>
      )}
    </Drawer>
  );
}
