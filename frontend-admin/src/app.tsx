import type { Settings as LayoutSettings } from '@ant-design/pro-components';
import { SettingDrawer } from '@ant-design/pro-components';
import { dashboardPages } from '@root/config/routes/dashboard';
import { loginPath, passwordPath } from '@root/config/routes/paths';
import { canonicalPath } from '@root/config/routes/redirects';
import type { RequestConfig, RunTimeLayoutConfig } from '@umijs/max';
import { history, Link } from '@umijs/max';
import dayjs from 'dayjs';
import relativeTime from 'dayjs/plugin/relativeTime';
import React from 'react';
import AdminAvatar from '@/components/AdminAvatar';
import { menuIcons } from '@/components/menuIcons';

dayjs.extend(relativeTime);

import {
  AvatarDropdown,
  ErrorBoundary,
  Footer,
  LangDropdown,
  OfflineBanner,
} from '@/components';
import ExceptionResult from '@/components/ExceptionResult';
import type {
  AdminUser,
  BackendMenu,
  PublicSettings,
} from '@/services/backend';
import {
  getAdminTokens,
  getCurrentAdmin,
  getCurrentAdminMenus,
  getPublicSettings,
} from '@/services/backend';
import { isLayoutLocaleEnabled, usesBreadcrumbActions } from '@/utils/layout';
import defaultSettings from '../config/defaultSettings';
import { errorConfig } from './requestErrorConfig';

const isDev = process.env.NODE_ENV === 'development';

type RuntimeMenu = Omit<
  BackendMenu,
  'icon' | 'children' | 'path' | 'target'
> & {
  icon?: React.ReactNode;
  path?: string;
  target?: string;
  children?: RuntimeMenu[];
};

function toRuntimeMenu(menu: BackendMenu): RuntimeMenu {
  return {
    ...menu,
    path: menu.path ?? undefined,
    target: menu.target ?? undefined,
    icon: menu.icon ? menuIcons[menu.icon] : undefined,
    children: menu.children?.map(toRuntimeMenu),
  };
}

function renderMenuIcon(icon: React.ReactNode, title: React.ReactNode) {
  if (!icon || !React.isValidElement<{ children?: React.ReactNode }>(title)) {
    return title;
  }

  // ProLayout only renders icons at selected depths. Keep its title and add
  // the configured icon when it has been omitted.
  const children = React.Children.toArray(title.props.children);
  if (
    children.some(
      (child) =>
        React.isValidElement<{ children?: React.ReactNode }>(child) &&
        child.props.children === icon,
    )
  ) {
    return title;
  }

  return React.cloneElement(
    title,
    undefined,
    <span className="admin-menu-icon" aria-hidden="true">
      {icon}
    </span>,
    ...children,
  );
}

function getLoginRedirect(): string {
  const { pathname, search, hash } = history.location;
  return `${loginPath}?redirect=${encodeURIComponent(pathname + search + hash)}`;
}

export async function getInitialState(): Promise<{
  settings?: Partial<LayoutSettings>;
  currentUser?: AdminUser;
  fetchUserInfo?: () => Promise<AdminUser | undefined>;
  settingDrawerOpen?: boolean;
  menuRevision?: number;
  publicSettings?: PublicSettings;
}> {
  const fetchUserInfo = async () => {
    if (!getAdminTokens()) return undefined;
    try {
      return await getCurrentAdmin();
    } catch {
      return undefined;
    }
  };
  const settings = { ...defaultSettings } as Partial<LayoutSettings>;
  if (isDev) {
    settings.layout = 'side';
    settings.footerRender = false;
  }
  const publicSettings = await getPublicSettings().catch(() => undefined);
  if (publicSettings) {
    if (publicSettings.system_name) settings.title = publicSettings.system_name;
    settings.footerRender = publicSettings.footer_enabled ? undefined : false;
  }
  const { pathname: original, search, hash } = history.location;
  const pathname = canonicalPath(original);
  // 直接打开旧书签时保留查询参数和锚点（含登录后返回地址）。
  if (pathname !== (original.replace(/\/$/, '') || '/')) {
    history.replace(pathname + search + hash);
  }
  const isPublicPage =
    pathname === loginPath || /^\/exception\/(403|404|500)\/?$/.test(pathname);

  if (isPublicPage) {
    return {
      fetchUserInfo,
      settings,
      publicSettings,
      settingDrawerOpen: false,
    };
  }

  const currentUser = await fetchUserInfo();
  if (!currentUser) history.replace(getLoginRedirect());

  return {
    fetchUserInfo,
    publicSettings,
    currentUser,
    settings,
    settingDrawerOpen: false,
  };
}

export const layout: RunTimeLayoutConfig = ({
  initialState,
  setInitialState,
}) => ({
  menu: {
    params: { revision: initialState?.menuRevision ?? 0 },
    request: async () => {
      if (
        !initialState?.currentUser ||
        initialState.currentUser.must_change_password
      )
        return [];
      const menus = await getCurrentAdminMenus();
      return [
        {
          name: '仪表盘',
          path: '/dashboard',
          icon: menuIcons.dashboard,
          children: dashboardPages.map(({ name, path, icon }) => ({
            name,
            path,
            icon: menuIcons[icon],
          })),
        },
        ...menus.map(toRuntimeMenu),
      ];
    },
  },
  subMenuItemRender: (item, dom) => renderMenuIcon(item.icon, dom),
  menuItemRender: (item, dom) => {
    const title = renderMenuIcon(item.icon, dom);
    if (!item.path) return title;
    if (item.target) {
      return (
        <a href={item.path} rel="noreferrer" target={item.target}>
          {title}
        </a>
      );
    }
    return (
      <Link to={item.path} prefetch>
        {title}
      </Link>
    );
  },
  actionsRender: () => {
    const localeEnabled = isLayoutLocaleEnabled(initialState?.settings);
    return localeEnabled && !usesBreadcrumbActions(initialState?.settings)
      ? [<LangDropdown key="lang" />]
      : [];
  },
  avatarProps: usesBreadcrumbActions(initialState?.settings)
    ? undefined
    : {
        title: initialState?.currentUser?.name,
        icon: (
          <AdminAvatar
            avatar={
              initialState?.currentUser?.must_change_password
                ? null
                : initialState?.currentUser?.avatar
            }
          />
        ),
        render: (_, avatarChildren) => (
          <AvatarDropdown>{avatarChildren}</AvatarDropdown>
        ),
      },
  onPageChange: () => {
    const pathname = canonicalPath(history.location.pathname);
    if (
      initialState?.currentUser?.must_change_password &&
      ![passwordPath, loginPath].includes(pathname)
    ) {
      history.replace(passwordPath);
      return;
    }
    if (!initialState?.currentUser && pathname !== loginPath) {
      history.replace(getLoginRedirect());
    }
  },
  links: isDev
    ? [
        <Link key="openapi" to="/umi/plugin/openapi" target="_blank">
          <span>OpenAPI 文档</span>
        </Link>,
      ]
    : [],
  ErrorBoundary,
  unAccessible: <ExceptionResult status="403" />,
  menuHeaderRender: undefined,
  childrenRender: (children) => (
    <>
      {children}
      <SettingDrawer
        disableUrlParams
        enableDarkTheme
        collapse={initialState?.settingDrawerOpen}
        onCollapseChange={(open) => {
          setInitialState((state) => ({ ...state, settingDrawerOpen: open }));
        }}
        settings={initialState?.settings}
        onSettingChange={(settings) => {
          setInitialState((state) => ({ ...state, settings }));
        }}
      />
    </>
  ),
  ...initialState?.settings,
  footerRender:
    initialState?.settings?.footerRender === false
      ? false
      : () => <Footer config={initialState?.publicSettings} />,
});

export const request: RequestConfig = {
  baseURL: process.env.UMI_APP_BACKEND_API_BASE_URL || '',
  ...errorConfig,
};

export function rootContainer(container: React.ReactNode) {
  return (
    <>
      <OfflineBanner />
      <ErrorBoundary>{container}</ErrorBoundary>
    </>
  );
}
