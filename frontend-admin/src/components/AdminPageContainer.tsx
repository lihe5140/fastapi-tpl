import {
  PageContainer,
  type PageContainerProps,
  RouteContext,
} from '@ant-design/pro-components';
import { useLocation, useModel } from '@umijs/max';
import { Button } from 'antd';
import { clsx } from 'clsx';
import { useContext } from 'react';
import {
  isLayoutLocaleEnabled,
  menuTrail,
  usesBreadcrumbActions,
} from '@/utils/layout';
import AdminAvatar from './AdminAvatar';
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
  const pageProps = {
    breadcrumb,
    ...props,
    className: clsx(
      props.className,
      props.title === false && 'admin-breadcrumb-page',
    ),
  };
  const settings = initialState?.settings;
  const user = initialState?.currentUser;
  if (!usesBreadcrumbActions(settings) || !user) {
    return <PageContainer {...pageProps} />;
  }

  return (
    <PageContainer
      {...pageProps}
      breadcrumbRender={(_, breadcrumb) => (
        <div className="admin-breadcrumb-row">
          <div className="admin-breadcrumb-trail">{breadcrumb}</div>
          <div className="admin-breadcrumb-actions">
            <AvatarDropdown>
              <Button
                type="text"
                icon={
                  <AdminAvatar
                    avatar={user.must_change_password ? null : user.avatar}
                  />
                }
                title={user.username}
              >
                <span className="admin-breadcrumb-username">{user.name}</span>
              </Button>
            </AvatarDropdown>
            {isLayoutLocaleEnabled(settings) && <LangDropdown />}
          </div>
        </div>
      )}
    />
  );
}
