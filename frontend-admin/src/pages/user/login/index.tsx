import { LockOutlined, UserOutlined } from '@ant-design/icons';
import { LoginForm, ProFormText } from '@ant-design/pro-components';
import { history, SelectLang, useModel } from '@umijs/max';
import { Alert } from 'antd';
import { createStyles } from 'antd-style';
import React, { useState } from 'react';
import { Footer } from '@/components';
import { getCurrentAdmin, loginAdmin } from '@/services/backend';

const useStyles = createStyles(({ token }) => ({
  container: {
    display: 'flex',
    minHeight: '100vh',
    flexDirection: 'column',
    overflow: 'auto',
    backgroundColor: token.colorBgLayout,
    backgroundImage:
      "linear-gradient(135deg, rgba(240, 247, 255, 0.96), rgba(247, 249, 252, 0.9)), url('https://mdn.alipayobjects.com/yuyan_qk0oxh/afts/img/V-_oS6r-i7wAAAAAAAAAAAAAFl94AQBr')",
    backgroundPosition: 'center',
    backgroundSize: 'cover',
  },
  language: {
    position: 'fixed',
    top: 16,
    right: 24,
    zIndex: 1,
    width: 42,
    height: 42,
    borderRadius: token.borderRadius,
    lineHeight: '42px',
    textAlign: 'center',
    ':hover': {
      backgroundColor: token.colorBgTextHover,
    },
  },
  content: {
    display: 'flex',
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: '40px 16px',
  },
  loginForm: {
    width: '100%',
    maxWidth: 440,
    borderRadius: token.borderRadiusLG,
    backgroundColor: token.colorBgContainer,
    boxShadow: token.boxShadowSecondary,
  },
}));

function getSafeRedirect(): string {
  const redirect = new URLSearchParams(window.location.search).get('redirect');
  if (!redirect?.startsWith('/') || /^\/[\\/]/.test(redirect)) {
    return '/welcome';
  }

  try {
    const parsed = new URL(redirect, window.location.origin);
    return parsed.origin === window.location.origin
      ? `${parsed.pathname}${parsed.search}${parsed.hash}`
      : '/welcome';
  } catch {
    return '/welcome';
  }
}

const LoginPage: React.FC = () => {
  const { styles } = useStyles();
  const { setInitialState } = useModel('@@initialState');
  const [error, setError] = useState<string>();

  const onFinish = async (values: { username: string; password: string }) => {
    setError(undefined);
    try {
      await loginAdmin(values.username, values.password);
      const currentUser = await getCurrentAdmin();
      setInitialState((state) => ({ ...state, currentUser }));
      history.replace(getSafeRedirect());
      return true;
    } catch (loginError) {
      const apiError = loginError as {
        data?: { detail?: string };
        response?: { data?: { detail?: string } };
      };
      setError(
        apiError.response?.data?.detail ??
          apiError.data?.detail ??
          '登录失败，请检查账号和密码后重试。',
      );
      return false;
    }
  };

  return (
    <div className={styles.container}>
      <div className={styles.language} data-lang>
        {SelectLang && <SelectLang />}
      </div>
      <div className={styles.content}>
        <LoginForm<{ username: string; password: string }>
          className={styles.loginForm}
          contentStyle={{ minWidth: 300, maxWidth: '75vw' }}
          logo={<img alt="管理后台" src="/logo.svg" />}
          title="管理后台"
          subTitle="欢迎登录 FastAPI 管理平台"
          onFinish={onFinish}
        >
          {error && (
            <Alert className="mb-6" message={error} showIcon type="error" />
          )}
          <ProFormText
            name="username"
            fieldProps={{
              size: 'large',
              prefix: <UserOutlined />,
              autoComplete: 'username',
            }}
            placeholder="管理员账号"
            rules={[{ required: true, message: '请输入管理员账号' }]}
          />
          <ProFormText.Password
            name="password"
            fieldProps={{
              size: 'large',
              prefix: <LockOutlined />,
              autoComplete: 'current-password',
            }}
            placeholder="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          />
        </LoginForm>
      </div>
      <Footer />
    </div>
  );
};

export default LoginPage;
