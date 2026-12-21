import { loginPath } from '@root/config/routes/paths';
import { Button, Form, Input, message } from 'antd';
import { useState } from 'react';
import {
  adminRequest,
  backendError,
  clearAdminTokens,
} from '@/services/backend';

type PasswordValues = {
  current_password: string;
  new_password: string;
  confirm_password: string;
};

export default function ChangePasswordForm() {
  const [saving, setSaving] = useState(false);
  const save = async ({ current_password, new_password }: PasswordValues) => {
    if (saving) return;
    setSaving(true);
    try {
      await adminRequest('/api/v1/admin/auth/password', {
        method: 'POST',
        data: { current_password, new_password },
      });
      clearAdminTokens();
      message.success('密码已更新，请重新登录');
      window.location.replace(loginPath);
    } catch (error) {
      message.error(backendError(error));
      setSaving(false);
    }
  };
  return (
    <Form<PasswordValues>
      variant="outlined"
      colon={false}
      labelCol={{ sm: { flex: '100px' } }}
      wrapperCol={{ sm: { flex: 1 } }}
      onFinish={save}
      style={{ maxWidth: 620 }}
    >
      <Form.Item
        name="current_password"
        label="当前密码"
        rules={[{ required: true, message: '请输入当前密码' }]}
      >
        <Input.Password
          autoComplete="current-password"
          placeholder="请输入当前密码"
          maxLength={256}
        />
      </Form.Item>
      <Form.Item
        name="new_password"
        dependencies={['current_password']}
        label="新密码"
        rules={[
          {
            required: true,
            min: 8,
            max: 256,
            message: '新密码长度为 8 至 256 个字符',
          },
          ({ getFieldValue }) => ({
            validator: (_, v) =>
              v && v === getFieldValue('current_password')
                ? Promise.reject(new Error('新密码不能与当前密码相同'))
                : Promise.resolve(),
          }),
        ]}
      >
        <Input.Password
          autoComplete="new-password"
          placeholder="请输入新密码"
          maxLength={256}
        />
      </Form.Item>
      <Form.Item
        name="confirm_password"
        dependencies={['new_password']}
        label="确认密码"
        rules={[
          { required: true, message: '请再次输入新密码' },
          ({ getFieldValue }) => ({
            validator: (_, v) =>
              v && v !== getFieldValue('new_password')
                ? Promise.reject(new Error('两次输入的新密码不一致'))
                : Promise.resolve(),
          }),
        ]}
      >
        <Input.Password
          autoComplete="new-password"
          placeholder="请再次输入新密码"
          maxLength={256}
        />
      </Form.Item>
      <Button type="primary" htmlType="submit" loading={saving}>
        更新密码
      </Button>
    </Form>
  );
}
