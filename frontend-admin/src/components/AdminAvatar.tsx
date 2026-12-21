import { UserOutlined } from '@ant-design/icons';
import { Avatar } from 'antd';
import { useEffect, useState } from 'react';
import { adminRequest } from '@/services/backend';

// 页头和资料卡片同时渲染时共享下载请求，完成后不保留图片缓存。
const pending = new Map<string, Promise<Blob>>();
function loadAvatar(path: string) {
  const existing = pending.get(path);
  if (existing) return existing;
  const request = adminRequest<Blob>(path, {
    method: 'GET',
    responseType: 'blob',
  }).finally(() => pending.delete(path));
  pending.set(path, request);
  return request;
}

export default function AdminAvatar({
  avatar,
  size = 24,
}: {
  avatar?: string | null;
  size?: number;
}) {
  const [image, setImage] = useState<string>();
  useEffect(() => {
    setImage(undefined);
    if (
      !avatar ||
      (!/^\/api\/v1\/admin\/auth\/avatar\/[a-f0-9]{32}\.webp$/.test(avatar) &&
        !/^\/api\/v1\/admin\/users\/\d+\/avatar\/[a-f0-9]{32}$/.test(avatar))
    )
      return;
    let active = true;
    let url: string | undefined;
    loadAvatar(avatar)
      .then((blob) => {
        if (active) {
          url = URL.createObjectURL(blob);
          setImage(url);
        }
      })
      .catch(() => {
        /* 文件不存在时保留默认头像 */
      });
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [avatar]);
  return <Avatar size={size} src={image} icon={<UserOutlined />} />;
}
