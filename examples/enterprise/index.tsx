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

type Equipment = { id: number; serial: string; name: string };
const endpoint = '/api/v1/admin/equipment';

export default function EquipmentPageView() {
  const [pageError, setPageError] =
    useState<ReturnType<typeof getPageErrorStatus>>();
  const [canCreate, setCanCreate] = useState(false);
  const saving = useRef(false);
  const action = useRef<ActionType | undefined>(undefined);
  if (pageError) {
    return (
      <AdminPageContainer title="设备台账">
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
    <AdminPageContainer title="设备台账">
      <ProTable<Equipment>
        actionRef={action}
        rowKey="id"
        columns={[
          { title: '设备编号', dataIndex: 'serial', search: false },
          { title: '设备名称', dataIndex: 'name' },
        ]}
        request={async ({ current, pageSize, name }) => {
          try {
            const page = await adminRequest<{
              items: Equipment[];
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
                <DrawerForm<{ name: string; serial: string }>
                  key="create"
                  name="equipment_create"
                  title="登记设备"
                  drawerProps={{ destroyOnHidden: true }}
                  width="min(480px, 100vw)"
                  submitter={{
                    searchConfig: { submitText: '保存', resetText: '取消' },
                  }}
                  trigger={<Button type="primary">登记设备</Button>}
                  onFinish={async (data) => {
                    if (saving.current) return false;
                    saving.current = true;
                    try {
                      await adminRequest(endpoint, { method: 'POST', data });
                      message.success('设备已登记');
                      action.current?.reload();
                      return true;
                    } catch (error) {
                      message.error(backendError(error));
                      return false;
                    } finally {
                      saving.current = false;
                    }
                  }}
                >
                  <ProFormText
                    name="serial"
                    label="设备编号"
                    rules={[{ required: true, whitespace: true, max: 64 }]}
                  />
                  <ProFormText
                    name="name"
                    label="设备名称"
                    rules={[{ required: true, whitespace: true, max: 100 }]}
                  />
                </DrawerForm>,
              ]
        }
      />
    </AdminPageContainer>
  );
}
