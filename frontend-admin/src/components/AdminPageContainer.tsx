import { UserOutlined } from '@ant-design/icons';
import {
  PageContainer,
  type PageContainerProps,
  RouteContext,
} from '@ant-design/pro-components';
import { useLocation, useModel } from '@umijs/max';
import { Button } from 'antd';
import { useContext } from 'react';
import {
  isLayoutLocaleEnabled,
  menuTrail,
  usesBreadcrumbActions,
} from '@/utils/layout';
import { AvatarDropdown } from './RightContent/AvatarDropdown';
import { LangDropdown } from './RightContent/LangDropdown';
import './AdminPageContainer.css';

export default function AdminPageContainer(props: PageContainerProps) {
  const { initialState } = useModel('@@initialState');
  const { menuData, breadcrumb: defaultBreadcrumb } = useContext(RouteContext);
  const { pathname } = useLocation();
  const items = menuTrail(menuData ?? [], pathname.replace(/\/$/, ''))
    ?.filter((menu) => menu.name && !menu.hideInBreadcrumb)
    .map((menu) => ({ title: menu.name, key: menu.key ?? menu.path }));
  const breadcrumb = items
    ? { items: items.length >= 2 ? items : undefined }
    : defaultBreadcrumb;
  const settings = initialState?.settings;
  const username = initialState?.currentUser?.username;
  if (!usesBreadcrumbActions(settings) || !username) {
    return <PageContainer breadcrumb={breadcrumb} {...props} />;
  }

  return (
    <PageContainer
      breadcrumb={breadcrumb}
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
