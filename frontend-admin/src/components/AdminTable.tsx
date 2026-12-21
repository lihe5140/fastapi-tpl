import { ProTable, type ProTableProps } from '@ant-design/pro-components';
import { Alert, Button, message } from 'antd';
import { useState, useSyncExternalStore } from 'react';
import { TableSkeleton } from '@/components/Skeleton';
import { backendError, getAdminModuleData } from '@/services/backend';
import { getPageErrorStatus } from '@/utils/pageError';
import AdminPageContainer from './AdminPageContainer';
import ExceptionResult from './ExceptionResult';
import './AdminTable.css';

export type AdminRecord = {
  id?: number | string;
  code?: string;
  path?: string;
  parent_id?: number | null;
  children?: AdminRecord[];
  [key: string]: unknown;
};

export type AdminPageData = {
  items: AdminRecord[];
  total: number;
};

type AdminTableProps = Omit<
  ProTableProps<AdminRecord, Record<string, unknown>>,
  'request' | 'search' | 'pagination'
> & {
  endpoint: string;
  paginated?: boolean;
  pageSizeOptions?: number[];
  filters?: string[];
  sortFields?: string[];
  onRecordsLoaded?: (records: AdminRecord[], page?: AdminPageData) => void;
  sidebar?: React.ReactNode;
  children?: React.ReactNode;
};

const compactSearchQuery = '(max-width: 767px), (max-height: 620px)';

function subscribeToCompactSearch(onChange: () => void) {
  const media = window.matchMedia(compactSearchQuery);
  media.addEventListener('change', onChange);
  return () => media.removeEventListener('change', onChange);
}

export default function AdminTable({
  endpoint,
  paginated,
  pageSizeOptions,
  filters,
  sortFields,
  onRecordsLoaded,
  sidebar,
  children,
  ...tableProps
}: AdminTableProps) {
  const [loadError, setLoadError] = useState<string>();
  const [initial, setInitial] = useState(true);
  const [pageError, setPageError] =
    useState<ReturnType<typeof getPageErrorStatus>>();
  const compactSearch = useSyncExternalStore(
    subscribeToCompactSearch,
    () => window.matchMedia(compactSearchQuery).matches,
    () => false,
  );

  const retry = () => {
    setInitial(true);
    setPageError(undefined);
    setLoadError(undefined);
  };
  if (loadError) {
    return (
      <AdminPageContainer title={false}>
        <Alert
          type="error"
          title={loadError}
          action={<Button onClick={retry}>重试</Button>}
        />
      </AdminPageContainer>
    );
  }
  if (pageError) {
    return (
      <AdminPageContainer title={false}>
        <ExceptionResult
          status={pageError}
          onRetry={pageError === '500' ? retry : undefined}
        />
      </AdminPageContainer>
    );
  }

  const table = (
    <ProTable<AdminRecord, Record<string, unknown>>
      className="admin-table"
      cardProps={{ className: 'admin-table-card' }}
      tableClassName="admin-table-data"
      rowKey={(record) =>
        String(record.id ?? record.code ?? record.path ?? record.username)
      }
      search={
        filters?.length
          ? compactSearch
            ? { filterType: 'light' }
            : { labelWidth: 88, defaultCollapsed: true }
          : false
      }
      pagination={
        paginated
          ? {
              defaultPageSize: 20,
              ...(pageSizeOptions && {
                pageSizeOptions,
                showSizeChanger: true,
                showTotal: (total: number) => `共 ${total} 条`,
              }),
            }
          : false
      }
      request={async (params, sort) => {
        const query: Record<string, string | number> = {};
        const order = sortFields?.find((field) => sort?.[field]);
        if (order) {
          query.sort_by = order;
          query.sort_order = sort[order] === 'ascend' ? 'asc' : 'desc';
        }
        if (paginated) {
          query.page = Number(params.current ?? 1);
          query.page_size = Number(params.pageSize ?? 20);
        }
        for (const field of filters ?? []) {
          const value = params[field];
          if (typeof value === 'string' || typeof value === 'number') {
            query[field] = value;
          }
        }

        try {
          const result = await getAdminModuleData<
            AdminRecord[] | AdminPageData
          >(endpoint, query);
          const records = Array.isArray(result) ? result : result.items;
          onRecordsLoaded?.(
            records,
            Array.isArray(result) ? undefined : result,
          );
          return {
            data: records,
            success: true,
            total: Array.isArray(result) ? result.length : result.total,
          };
        } catch (error) {
          const status = getPageErrorStatus(error);
          if (status) setPageError(status);
          else if (initial) setLoadError(backendError(error));
          else message.error(backendError(error));
          return { data: [], success: false, total: 0 };
        }
      }}
      options={{ density: true, setting: true }}
      cardBordered
      bordered={false}
      scroll={{ x: 'max-content', y: '100%' }}
      {...tableProps}
      loading={initial ? false : tableProps.loading}
      locale={
        initial
          ? { ...tableProps.locale, emptyText: <TableSkeleton /> }
          : tableProps.locale
      }
      onLoad={(data) => {
        setInitial(false);
        tableProps.onLoad?.(data);
      }}
    />
  );
  return (
    <AdminPageContainer className="admin-table-page" title={false}>
      {sidebar ? (
        <div className="admin-table-split">
          {sidebar}
          {table}
        </div>
      ) : (
        table
      )}
      {children}
    </AdminPageContainer>
  );
}
