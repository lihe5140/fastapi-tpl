import { Skeleton } from 'antd';
import type { ReactNode } from 'react';
import { useDelayedLoading } from '@/hooks/useDelayedLoading';
import './index.css';

function Placeholder({
  children,
  kind,
}: {
  children: ReactNode;
  kind: string;
}) {
  const visible = useDelayedLoading(true);
  return (
    <div
      role="status"
      aria-label="正在加载"
      aria-busy="true"
      className={`admin-placeholder placeholder-${kind}`}
    >
      {visible && <div aria-hidden="true">{children}</div>}
    </div>
  );
}

export function CardSkeleton() {
  return (
    <Placeholder kind="card">
      <Skeleton active paragraph={{ rows: 3 }} />
    </Placeholder>
  );
}

export function PageSkeleton() {
  return (
    <div className="admin-page-placeholder">
      <CardSkeleton />
    </div>
  );
}

export function TableSkeleton({ rows = 8 }: { rows?: number }) {
  return (
    <Placeholder kind="table">
      {['22%', '36%', '24%', '18%'].map((width) => (
        <div key={width} style={{ width }}>
          <Skeleton active title={false} paragraph={{ rows, width: '78%' }} />
        </div>
      ))}
    </Placeholder>
  );
}

export function TreeSkeleton() {
  return (
    <Placeholder kind="tree">
      <Skeleton
        active
        title={false}
        paragraph={{
          rows: 6,
          width: ['60%', '72%', '54%', '66%', '48%', '70%'],
        }}
      />
    </Placeholder>
  );
}

export function FormSkeleton({
  rows = 5,
  tree = false,
}: {
  rows?: number;
  tree?: boolean;
}) {
  return (
    <Placeholder kind="form">
      <Skeleton active title={false} paragraph={{ rows, width: '100%' }} />
      {tree && (
        <div className="placeholder-tree">
          <Skeleton active title={false} paragraph={{ rows: 5 }} />
        </div>
      )}
    </Placeholder>
  );
}
