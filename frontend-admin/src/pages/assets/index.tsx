import {
  type ActionType,
  DrawerForm,
  ProFormText,
  ProTable,
} from '@ant-design/pro-components';
import { Button, message } from 'antd';
import { useRef, useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import ExceptionResult from '@/components/ExceptionResult';
import { adminRequest, backendError } from '@/services/backend';
import { getPageErrorStatus } from '@/utils/pageError';

type Asset = { id: number; name: string };
const endpoint = '/api/v1/admin/assets';

export default function Assets() {
  const [pageError, setPageError] =
    useState<ReturnType<typeof getPageErrorStatus>>();
  const [canCreate, setCanCreate] = useState(false);
  const action = useRef<ActionType | undefined>(undefined);
  if (pageError) {
    return (
      <AdminPageContainer title="资产登记">
        <ExceptionResult
          status={pageError}
          onRetry={
            pageError === '500' ? () => setPageError(undefined) : undefined
          }
        />
      </AdminPageContainer>
    );
  }

  return (
    <AdminPageContainer title="资产登记">
      <ProTable<Asset>
        actionRef={action}
        rowKey="id"
        columns={[
          { title: '资产编号', dataIndex: 'id', search: false },
          { title: '资产名称', dataIndex: 'name' },
        ]}
        request={async ({ current, pageSize, name }) => {
          try {
            const page = await adminRequest<{
              items: Asset[];
              total: number;
              can_create: boolean;
            }>(endpoint, {
              method: 'GET',
              params: { page: current, page_size: pageSize, name },
            });
            setCanCreate(page.can_create);
            return { data: page.items, total: page.total, success: true };
          } catch (error) {
            setCanCreate(false);
            const status = getPageErrorStatus(error);
            if (status) setPageError(status);
            else message.error(backendError(error));
            return { data: [], success: false };
          }
        }}
        toolBarRender={() =>
          !canCreate
            ? []
            : [
                <DrawerForm<{ name: string }>
                  key="create"
                  title="登记资产"
                  drawerProps={{ destroyOnHidden: true }}
                  width="min(480px, 100vw)"
                  submitter={{
                    searchConfig: { submitText: '保存', resetText: '取消' },
                  }}
                  trigger={<Button type="primary">登记资产</Button>}
                  onFinish={async (data) => {
                    try {
                      await adminRequest(endpoint, { method: 'POST', data });
                      message.success('资产已登记');
                      action.current?.reload();
                      return true;
                    } catch (error) {
                      message.error(backendError(error));
                      return false;
                    }
                  }}
                >
                  <ProFormText
                    name="name"
                    label="资产名称"
                    rules={[{ required: true, whitespace: true, max: 100 }]}
                  />
                </DrawerForm>,
              ]
        }
      />
    </AdminPageContainer>
  );
}
