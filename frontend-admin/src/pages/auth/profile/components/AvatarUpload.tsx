import { CameraOutlined } from '@ant-design/icons';
import { Button, Modal, message, Popconfirm, Upload } from 'antd';
import { useEffect, useState } from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import { adminRequest, backendError } from '@/services/backend';

export default function AvatarUpload({
  avatar,
  onChange,
}: {
  avatar?: string | null;
  onChange: (avatar: string | null) => void;
}) {
  const [file, setFile] = useState<File>();
  const [preview, setPreview] = useState<string>();
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  const change = async (image?: File) => {
    if (saving) return;
    setSaving(true);
    try {
      const data = new FormData();
      if (image) data.append('file', image);
      const result = await adminRequest<{ avatar: string | null }>(
        '/api/v1/admin/auth/avatar',
        image ? { method: 'POST', data } : { method: 'DELETE' },
      );
      onChange(result.avatar);
      setFile(undefined);
      message.success(image ? '头像已更新' : '已恢复默认头像');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };
  return (
    <>
      <Upload
        accept="image/jpeg,image/png,image/webp"
        disabled={saving}
        showUploadList={false}
        beforeUpload={(image) => {
          if (
            !['image/jpeg', 'image/png', 'image/webp'].includes(image.type) ||
            image.size > 2 * 1024 * 1024
          ) {
            message.error('请选择不超过 2 MB 的 JPG、PNG 或 WebP 图片');
          } else setFile(image);
          return Upload.LIST_IGNORE;
        }}
      >
        <button
          type="button"
          className="profile-photo"
          aria-label="更换头像"
          title="更换头像"
          disabled={saving}
        >
          <AdminAvatar avatar={avatar} size={80} />
          <CameraOutlined />
        </button>
      </Upload>
      {avatar && (
        <Popconfirm title="恢复默认头像？" onConfirm={() => change()}>
          <Button type="link" size="small" disabled={saving}>
            恢复默认头像
          </Button>
        </Popconfirm>
      )}
      <Modal
        title="更换头像"
        width={360}
        open={!!file}
        confirmLoading={saving}
        onOk={() => change(file)}
        onCancel={() => {
          if (!saving) setFile(undefined);
        }}
        okText="确认上传"
        destroyOnHidden
      >
        <img src={preview} alt="头像预览" className="profile-preview" />
      </Modal>
    </>
  );
}
