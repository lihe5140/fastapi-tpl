import { LockOutlined, UserOutlined } from '@ant-design/icons';
import { LoginForm, ProFormText } from '@ant-design/pro-components';
import { homePath, loginPath, passwordPath } from '@root/config/routes/paths';
import { canonicalPath } from '@root/config/routes/redirects';
import { SelectLang, useModel } from '@umijs/max';
import { Alert } from 'antd';
import { createStyles } from 'antd-style';
import React, { useState } from 'react';
import { Footer } from '@/components';
import { getCurrentAdmin, loginAdmin } from '@/services/backend';
import { brand } from '../../../../config/brand';

const useStyles = createStyles(({ token }) => ({
  container: {
    display: 'flex',
    minHeight: '100vh',
    flexDirection: 'column',
    overflow: 'auto',
    backgroundColor: token.colorBgLayout,
    backgroundImage:
      'linear-gradient(42deg, #fff 23%, #f2f9fc 40%, #dceffa 59%, #e1e6f9 76%, #f9f9fd 100%)',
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
    flex: 1,
    padding: '32px 16px',
  },
  formHeading: {
    margin: '16px 0',
    borderBottom: `1px solid ${token.colorBorderSecondary}`,
    color: token.colorPrimary,
    fontSize: token.fontSize,
    fontWeight: 500,
    textAlign: 'center',
  },
  headingText: {
    display: 'inline-block',
    marginBottom: -1,
    padding: '12px 0',
    borderBottom: `2px solid ${token.colorPrimary}`,
  },
}));

function getSafeRedirect(): string {
  const redirect = new URLSearchParams(window.location.search).get('redirect');
  if (!redirect?.startsWith('/') || /^\/[\\/]/.test(redirect)) {
    return homePath;
  }

  try {
    const parsed = new URL(redirect, window.location.origin);
    if (
      canonicalPath(parsed.pathname) === loginPath ||
      parsed.pathname.startsWith('//')
    )
      return homePath;
    return parsed.origin === window.location.origin
      ? `${parsed.pathname}${parsed.search}${parsed.hash}`
      : homePath;
  } catch {
    return homePath;
  }
}

const LoginPage: React.FC = () => {
  const { styles } = useStyles();
  const { initialState } = useModel('@@initialState');
  const config = initialState?.publicSettings;
  const [error, setError] = useState<string>();

  const onFinish = async (values: { username: string; password: string }) => {
    setError(undefined);
    try {
      await loginAdmin(values.username, values.password);
      const currentUser = await getCurrentAdmin();
      window.location.replace(
        currentUser.must_change_password ? passwordPath : getSafeRedirect(),
      );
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
          contentStyle={{ maxWidth: '100%' }}
          logo={<img alt={brand.name} src={brand.logo} />}
          title={config?.login_title || config?.system_name || brand.loginTitle}
          subTitle={config?.login_description || undefined}
          submitter={{ searchConfig: { submitText: '登录' } }}
          onFinish={onFinish}
        >
          <h2 className={styles.formHeading}>
            <span className={styles.headingText}>账户密码登录</span>
          </h2>
          {error && (
            <Alert className="mb-6" message={error} showIcon type="error" />
          )}
          <ProFormText
            name="username"
            fieldProps={{
              size: 'large',
              variant: 'filled',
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
              variant: 'filled',
              prefix: <LockOutlined />,
              autoComplete: 'current-password',
            }}
            placeholder="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          />
        </LoginForm>
      </div>
      {config?.footer_enabled !== false && <Footer config={config} />}
    </div>
  );
};

export default LoginPage;
