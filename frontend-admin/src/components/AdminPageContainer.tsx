import { UserOutlined } from '@ant-design/icons';
import {
  PageContainer,
  type PageContainerProps,
} from '@ant-design/pro-components';
import { useModel } from '@umijs/max';
import { Button } from 'antd';
import { isLayoutLocaleEnabled, usesBreadcrumbActions } from '@/utils/layout';
import { AvatarDropdown } from './RightContent/AvatarDropdown';
import { LangDropdown } from './RightContent/LangDropdown';
import './AdminPageContainer.css';

export default function AdminPageContainer(props: PageContainerProps) {
  const { initialState } = useModel('@@initialState');
  const settings = initialState?.settings;
  const username = initialState?.currentUser?.username;
  if (!usesBreadcrumbActions(settings) || !username) {
    return <PageContainer {...props} />;
  }

  return (
    <PageContainer
      {...props}
      breadcrumbRender={(_, breadcrumb) => (
        <div className="admin-breadcrumb-row">
          <div className="admin-breadcrumb-trail">{breadcrumb}</div>
          <div className="admin-breadcrumb-actions">
            <AvatarDropdown>
              <Button type="text" icon={<UserOutlined />} title={username}>
                <span className="admin-breadcrumb-username">{username}</span>
              </Button>
            </AvatarDropdown>
            {isLayoutLocaleEnabled(settings) && <LangDropdown />}
          </div>
        </div>
      )}
    />
  );
}
