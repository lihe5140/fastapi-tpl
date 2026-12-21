import {
  InfoCircleOutlined,
  LockOutlined,
  LogoutOutlined,
  SkinOutlined,
  UserOutlined,
} from '@ant-design/icons';
import {
  changePasswordPath,
  homePath,
  loginPath,
  profilePath,
} from '@root/config/routes/paths';
import { history, useModel } from '@umijs/max';
import type { MenuProps } from 'antd';
import { Modal, Spin } from 'antd';
import React, { startTransition } from 'react';
import { logoutAdmin } from '@/services/backend';
import HeaderDropdown from '../HeaderDropdown';

type GlobalHeaderRightProps = {
  children?: React.ReactNode;
};

const menuItems: MenuProps['items'] = [
  { key: 'profile', icon: <UserOutlined />, label: '个人中心' },
  { key: 'password', icon: <LockOutlined />, label: '修改密码' },
  {
    key: 'theme',
    icon: <SkinOutlined />,
    label: '主题设置',
  },
  { key: 'about', icon: <InfoCircleOutlined />, label: '关于系统' },
  {
    type: 'divider' as const,
  },
  {
    key: 'logout',
    icon: <LogoutOutlined />,
    label: '退出登录',
  },
];

const loginOut = async () => {
  try {
    await logoutAdmin();
  } catch {
    // The local session is cleared even if the backend is unavailable.
  }
  const { pathname } = window.location;
  const searchParams = new URLSearchParams({
    redirect: homePath,
  });
  if (pathname !== loginPath) {
    history.replace({
      pathname: loginPath,
      search: searchParams.toString(),
    });
  }
};

export const AvatarDropdown: React.FC<GlobalHeaderRightProps> = ({
  children,
}) => {
  const { initialState, setInitialState } = useModel('@@initialState');

  const onMenuClick: MenuProps['onClick'] = (event) => {
    const { key } = event;
    if (key === 'logout') {
      startTransition(() => {
        setInitialState((s) => ({ ...s, currentUser: undefined }));
      });
      void loginOut();
      return;
    }
    if (key === 'about') {
      Modal.info({
        title: '关于系统',
        content: `管理后台模板版本 ${__APP_VERSION__}`,
        okText: '关闭',
      });
      return;
    }
    if (key === 'theme') {
      setInitialState((s) => ({ ...s, settingDrawerOpen: true }));
      return;
    }
    history.push(key === 'password' ? changePasswordPath : profilePath);
  };

  if (!initialState) {
    return <Spin size="small" />;
  }

  const { currentUser } = initialState;

  if (!currentUser) {
    return <Spin size="small" />;
  }

  return (
    <HeaderDropdown
      placement="bottomRight"
      menu={{
        selectedKeys: [],
        onClick: onMenuClick,
        items: currentUser.must_change_password
          ? menuItems.filter((item) => item?.key === 'logout')
          : menuItems,
      }}
      arrow
    >
      {children}
    </HeaderDropdown>
  );
};
