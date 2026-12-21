import { LockOutlined, UserOutlined } from '@ant-design/icons';
import { changePasswordPath, profilePath } from '@root/config/routes/paths';
import { history, useLocation, useModel } from '@umijs/max';
import { Button, Card, Divider, Menu, Result, Typography, theme } from 'antd';
import { type CSSProperties, useEffect, useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import { FormSkeleton } from '@/components/Skeleton';
import { backendError, getAdminModuleData } from '@/services/backend';
import ChangePasswordForm from '../components/ChangePasswordForm';
import AvatarUpload from './components/AvatarUpload';
import BasicSettings, { type Profile } from './components/BasicSettings';
import './profile.css';

export default function AdminProfile() {
  const { initialState, setInitialState } = useModel('@@initialState');
  const { token } = theme.useToken();
  const { search } = useLocation();
  const password = new URLSearchParams(search).get('tab') === 'password';
  const [profile, setProfile] = useState<Profile>();
  const [error, setError] = useState<string>();
  const [attempt, setAttempt] = useState(0);
  const user = initialState?.currentUser;
  useEffect(() => {
    if (!user || user.must_change_password) return;
    let active = true;
    setError(undefined);
    getAdminModuleData<Profile>('/api/v1/admin/auth/profile')
      .then((data) => {
        if (active) setProfile(data);
      })
      .catch((e) => {
        if (active) setError(backendError(e));
      });
    return () => {
      active = false;
    };
  }, [user?.id, user?.must_change_password, attempt]);
  const update = (data: Partial<Profile>) => {
    setProfile((old) => (old ? { ...old, ...data } : old));
    void setInitialState((state) => {
      const current = state?.currentUser;
      if (!current) return state;
      const {
        real_name = current.real_name,
        avatar = current.avatar,
        email = current.email,
        mobile = current.mobile,
      } = data;
      return {
        ...state,
        currentUser: {
          ...current,
          real_name,
          avatar,
          email,
          mobile,
          name: real_name || current.username,
        },
      };
    });
  };
  if (!user || user.must_change_password) return null;
  return (
    <AdminPageContainer
      className="profile-page"
      title={false}
      breadcrumb={{
        items: [
          { title: '个人中心' },
          { title: password ? '修改密码' : '基本设置' },
        ],
      }}
    >
      <div className="profile-layout">
        <Card
          className="profile-side"
          style={
            {
              '--profile-primary': token.colorPrimary,
              '--profile-selected-text': token.colorTextLightSolid,
            } as CSSProperties
          }
        >
          <div className="profile-identity">
            <AvatarUpload
              avatar={user.avatar}
              onChange={(avatar) => update({ avatar })}
            />
            <Typography.Title level={4}>{user.name}</Typography.Title>
            <Typography.Text type="secondary">{user.username}</Typography.Text>
          </div>
          <Divider />
          <Menu
            mode="inline"
            selectedKeys={[password ? 'password' : 'basic']}
            items={[
              { key: 'basic', icon: <UserOutlined />, label: '基本设置' },
              { key: 'password', icon: <LockOutlined />, label: '修改密码' },
            ]}
            onClick={({ key }) =>
              history.push(
                key === 'password' ? changePasswordPath : profilePath,
              )
            }
          />
        </Card>
        <Card className="profile-content">
          {password ? (
            <ChangePasswordForm />
          ) : profile ? (
            <BasicSettings
              profile={profile}
              onSave={({ real_name, email, mobile, position, bio }) =>
                update({ real_name, email, mobile, position, bio })
              }
            />
          ) : error ? (
            <Result
              status="error"
              title="资料加载失败"
              subTitle={error}
              extra={
                <Button onClick={() => setAttempt((n) => n + 1)}>重试</Button>
              }
            />
          ) : (
            <FormSkeleton />
          )}
        </Card>
      </div>
    </AdminPageContainer>
  );
}
