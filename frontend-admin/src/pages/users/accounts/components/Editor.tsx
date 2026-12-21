import {
  Alert,
  Avatar,
  Button,
  DatePicker,
  Form,
  Input,
  message,
  Radio,
  Space,
  Switch,
  Upload,
} from 'antd';
import dayjs from 'dayjs';
import { useRef, useState } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import { adminRequest } from '@/services/backend';
import { endpoint, type User } from '../model';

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

export default function Editor({
  user,
  resetId,
  close,
  reload,
}: {
  user?: User;
  resetId?: number;
  close: () => void;
  reload: () => void;
}) {
  const pending = useRef<Promise<string> | null>(null);
  const [avatar, setAvatar] = useState<string | null>();
  const [method, setMethod] = useState('mobile');
  const creating = !user && !resetId;
  return (
    <AdminEditorDrawer
      open
      compact
      title={resetId ? '重置密码' : user ? '编辑客户端用户' : '新增客户端用户'}
      confirmText={resetId ? '确认重置' : '保存'}
      onClose={close}
      initialValues={
        user
          ? {
              nickname: user.nickname,
              gender: user.gender,
              birthday: user.birthday ? dayjs(user.birthday) : null,
              signature: user.signature,
            }
          : { identity_type: 'mobile', enabled: true, gender: 0 }
      }
      onSave={async ({ confirm, enabled, birthday, ...values }) => {
        if (resetId)
          await adminRequest(`${endpoint}/${resetId}/reset-password`, {
            method: 'POST',
            data: { password: values.password },
          });
        else {
          const image = pending.current ? await pending.current : avatar;
          const avatar_data = image ? image.split(',')[1] : image;
          await adminRequest(user ? `${endpoint}/${user.id}` : endpoint, {
            method: user ? 'PATCH' : 'POST',
            data: {
              ...values,
              birthday: dayjs.isDayjs(birthday)
                ? birthday.format('YYYY-MM-DD')
                : null,
              avatar_data,
              ...(creating ? { status: enabled ? 'active' : 'disabled' } : {}),
            },
          });
        }
        message.success(resetId ? '密码已重置' : '保存成功');
        reload();
      }}
    >
      {resetId && (
        <Alert
          type="warning"
          showIcon
          title={`用户 #${resetId} 的所有会话将失效，下次登录必须修改密码。`}
          style={{ marginBottom: 18 }}
        />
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
      {!user && <Password />}
      {!resetId && (
        <>
          {user && (
            <Form.Item label="登录账号">
              {[user.mobile, user.email].filter(Boolean).join(' / ') || '—'}
            </Form.Item>
          )}
          <Form.Item label="头像">
            <Space>
              {avatar ? (
                <Avatar size={52} src={avatar} />
              ) : (
                <AdminAvatar
                  size={52}
                  avatar={avatar === null ? null : user?.avatar}
                />
              )}
              <Upload
                showUploadList={false}
                accept="image/jpeg,image/png,image/webp"
                beforeUpload={(file) => {
                  if (
                    file.size > 2097152 ||
                    !['image/jpeg', 'image/png', 'image/webp'].includes(
                      file.type,
                    )
                  ) {
                    message.error('请选择 2 MB 以内的 JPG、PNG 或 WebP 图片');
                    return false;
                  }
                  const reader = new FileReader();
                  const loading = new Promise<string>((resolve, reject) => {
                    reader.onload = () => resolve(String(reader.result));
                    reader.onerror = () => reject(reader.error);
                  });
                  pending.current = loading;
                  loading
                    .then((value) => {
                      if (pending.current === loading) setAvatar(value);
                    })
                    .catch(() => {
                      if (pending.current === loading) {
                        pending.current = null;
                        message.error('读取图片失败');
                      }
                    });
                  reader.readAsDataURL(file);
                  return false;
                }}
              >
                <Button>选择图片</Button>
              </Upload>
              {(avatar || user?.avatar) && (
                <Button
                  type="link"
                  onClick={() => {
                    pending.current = null;
                    setAvatar(null);
                  }}
                >
                  恢复默认
                </Button>
              )}
            </Space>
          </Form.Item>
          <Form.Item name="nickname" label="昵称">
            <Input maxLength={64} />
          </Form.Item>
          <Form.Item name="gender" label="性别">
            <Radio.Group
              options={[
                { label: '未知', value: 0 },
                { label: '男', value: 1 },
                { label: '女', value: 2 },
              ]}
            />
          </Form.Item>
          <Form.Item name="birthday" label="生日">
            <DatePicker style={{ width: '100%' }} maxDate={dayjs()} />
          </Form.Item>
          <Form.Item name="signature" label="个性签名">
            <Input.TextArea maxLength={255} showCount rows={3} />
          </Form.Item>
          {creating && (
            <Form.Item
              name="enabled"
              label="状态"
              valuePropName="checked"
              extra="首次登录需修改临时密码。"
            >
              <Switch checkedChildren="已启用" unCheckedChildren="已停用" />
            </Form.Item>
          )}
        </>
      )}
    </AdminEditorDrawer>
  );
}
