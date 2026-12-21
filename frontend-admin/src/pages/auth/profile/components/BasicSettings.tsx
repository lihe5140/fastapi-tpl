import { Button, Form, Input, message, Tag } from 'antd';
import { useState } from 'react';
import { adminRequest, backendError } from '@/services/backend';

type Editable = {
  real_name: string | null;
  email: string | null;
  mobile: string | null;
  position: string | null;
  bio: string | null;
};
export type Profile = Editable & {
  username: string;
  role_name: string;
  department_path: string | null;
  avatar: string | null;
};

export default function BasicSettings({
  profile,
  onSave,
}: {
  profile: Profile;
  onSave: (data: Profile) => void;
}) {
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm<Editable>();
  const save = async (values: Editable) => {
    if (saving) return;
    const changes = Object.fromEntries(
      Object.entries(values).filter(
        ([key, value]) => value !== profile[key as keyof Editable],
      ),
    );
    if (!Object.keys(changes).length) {
      message.info('资料未发生变化');
      return;
    }
    setSaving(true);
    try {
      const result = await adminRequest<Profile>('/api/v1/admin/auth/profile', {
        method: 'PATCH',
        data: changes,
      });
      const { real_name, email, mobile, position, bio } = result;
      form.setFieldsValue({ real_name, email, mobile, position, bio });
      onSave(result);
      message.success('基本信息已更新');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };
  return (
    <Form
      form={form}
      initialValues={profile}
      colon={false}
      variant="outlined"
      labelCol={{ sm: { flex: '100px' } }}
      wrapperCol={{ sm: { flex: 1 } }}
      onFinish={save}
      disabled={saving}
    >
      <Form.Item label="姓名" name="real_name">
        <Input maxLength={64} placeholder="请输入姓名" allowClear />
      </Form.Item>
      <Form.Item label="用户名">
        <Input readOnly value={profile.username} />
      </Form.Item>
      <Form.Item label="角色">
        <Tag>{profile.role_name}</Tag>
      </Form.Item>
      <Form.Item label="所属部门">
        <Input readOnly value={profile.department_path || '未分配'} />
      </Form.Item>
      <Form.Item
        label="邮箱"
        name="email"
        rules={[{ type: 'email', message: '请输入正确的邮箱地址' }]}
      >
        <Input maxLength={128} placeholder="请输入邮箱" allowClear />
      </Form.Item>
      <Form.Item
        label="手机号"
        name="mobile"
        rules={[
          { pattern: /^1[3-9][0-9]{9}$/, message: '请输入正确的 11 位手机号' },
        ]}
      >
        <Input maxLength={11} placeholder="请输入手机号" allowClear />
      </Form.Item>
      <Form.Item label="岗位" name="position">
        <Input maxLength={64} placeholder="请输入岗位" allowClear />
      </Form.Item>
      <Form.Item label="个人简介" name="bio">
        <Input.TextArea
          rows={3}
          maxLength={500}
          showCount
          placeholder="请输入个人简介"
        />
      </Form.Item>
      <Button type="primary" htmlType="submit" loading={saving}>
        更新基本信息
      </Button>
    </Form>
  );
}
