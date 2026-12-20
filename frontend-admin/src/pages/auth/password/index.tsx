import { ProForm, ProFormText } from '@ant-design/pro-components';
import { message } from 'antd';
import AdminPageContainer from '@/components/AdminPageContainer';
import {
  adminRequest,
  backendError,
  clearAdminTokens,
} from '@/services/backend';

export default function Password() {
  return (
    <AdminPageContainer title="修改本人密码">
      <ProForm<{ current_password: string; new_password: string }>
        style={{ maxWidth: 420 }}
        onFinish={async (data) => {
          try {
            await adminRequest('/api/v1/admin/auth/password', {
              method: 'POST',
              data,
            });
            clearAdminTokens();
            message.success('密码已更新，请重新登录');
            window.location.replace('/user/login');
          } catch (error) {
            message.error(backendError(error));
          }
        }}
      >
        <ProFormText.Password
          name="current_password"
          label="当前密码"
          fieldProps={{ autoComplete: 'current-password' }}
          rules={[{ required: true }]}
        />
        <ProFormText.Password
          name="new_password"
          label="新密码"
          fieldProps={{ autoComplete: 'new-password' }}
          rules={[{ required: true, min: 8, max: 256 }]}
        />
      </ProForm>
    </AdminPageContainer>
  );
}
