import { useQuery } from '@tanstack/react-query';
import { Alert, Form, Input, message, Radio } from 'antd';
import { useState } from 'react';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import { endpoint, type Management, type UserAction } from '../model';

function Password() {
  return (
    <>
      <Form.Item
        name="password"
        label="临时密码"
        rules={[
          {
            required: true,
            min: 12,
            max: 256,
            message: '请输入 12 至 256 位临时密码',
          },
        ]}
      >
        <Input.Password autoComplete="new-password" placeholder="至少 12 位" />
      </Form.Item>
      <Form.Item
        name="confirm"
        label="确认密码"
        dependencies={['password']}
        rules={[
          { required: true, message: '请再次输入密码' },
          ({ getFieldValue }) => ({
            validator(_, value) {
              return value === getFieldValue('password')
                ? Promise.resolve()
                : Promise.reject(new Error('两次密码不一致'));
            },
          }),
        ]}
      >
        <Input.Password autoComplete="new-password" />
      </Form.Item>
    </>
  );
}

const titles = {
  create: '新增客户端用户',
  reset: '重置密码',
  remark: '编辑管理备注',
  disable: '停用用户',
};

export default function Editor({
  action,
  close,
  reload,
}: {
  action: UserAction;
  close: () => void;
  reload: () => void;
}) {
  const [method, setMethod] = useState('mobile');
  const creating = action.kind === 'create';
  const path = creating ? endpoint : `${endpoint}/${action.id}`;
  const management = useQuery({
    queryKey: ['user-management', path],
    queryFn: () => getAdminModuleData<Management>(`${path}/management`),
    enabled: action.kind === 'remark',
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
  });
  return (
    <AdminEditorDrawer
      open
      title={titles[action.kind]}
      confirmText={
        action.kind === 'disable'
          ? '确认停用'
          : action.kind === 'reset'
            ? '重置密码'
            : '保存'
      }
      onClose={close}
      loading={management.isLoading}
      error={management.isError ? backendError(management.error) : undefined}
      onRetry={() => void management.refetch()}
      initialValues={{
        identity_type: 'mobile',
        remark: management.data?.remark,
      }}
      onSave={async (values) => {
        switch (action.kind) {
          case 'create':
            await adminRequest(endpoint, {
              method: 'POST',
              data: {
                identity_type: values.identity_type,
                identifier: String(values.identifier).trim(),
                password: values.password,
              },
            });
            break;
          case 'reset':
            await adminRequest(`${path}/reset-password`, {
              method: 'POST',
              data: { password: values.password },
            });
            break;
          case 'disable':
            await adminRequest(`${path}/status`, {
              method: 'PATCH',
              data: {
                status: 'disabled',
                reason: String(values.reason).trim(),
              },
            });
            break;
          case 'remark':
            await adminRequest(`${path}/remark`, {
              method: 'PATCH',
              data: { remark: String(values.remark ?? '').trim() || null },
            });
        }
        message.success('操作成功');
        reload();
      }}
    >
      {!creating && (
        <p>
          用户 #{action.id}　{action.nickname}
        </p>
      )}
      {action.kind === 'reset' && (
        <Alert
          type="warning"
          showIcon
          title="所有登录设备将退出，用户下次登录必须修改密码。"
          style={{ marginBottom: 18 }}
        />
      )}
      {action.kind === 'disable' && (
        <Form.Item
          name="reason"
          label="停用原因"
          extra="停用后所有会话立即失效，重新启用后需重新登录。"
          rules={[
            { required: true, whitespace: true, message: '请填写停用原因' },
            { max: 255 },
          ]}
        >
          <Input.TextArea
            rows={4}
            maxLength={255}
            showCount
            placeholder="请填写内部停用原因"
          />
        </Form.Item>
      )}
      {action.kind === 'remark' && (
        <Form.Item
          name="remark"
          label="管理备注"
          extra="仅授权管理员可见，留空保存可清除备注。"
          rules={[{ max: 500 }]}
        >
          <Input.TextArea
            rows={5}
            maxLength={500}
            showCount
            placeholder="请输入内部管理备注"
          />
        </Form.Item>
      )}
      {creating && (
        <>
          <Form.Item name="identity_type" label="登录方式">
            <Radio.Group
              optionType="button"
              buttonStyle="solid"
              options={[
                { label: '手机号', value: 'mobile' },
                { label: '邮箱', value: 'email' },
              ]}
              onChange={(e) => setMethod(e.target.value)}
            />
          </Form.Item>
          <Form.Item
            key={method}
            preserve={false}
            name="identifier"
            label={method === 'email' ? '邮箱' : '手机号'}
            rules={[
              { required: true, message: '请输入登录账号' },
              method === 'email'
                ? { type: 'email', max: 128, message: '请输入有效邮箱' }
                : { pattern: /^\+?[0-9]{7,15}$/, message: '请输入有效手机号' },
            ]}
          >
            <Input autoComplete="off" />
          </Form.Item>
        </>
      )}

      {(creating || action.kind === 'reset') && <Password />}
    </AdminEditorDrawer>
  );
}
