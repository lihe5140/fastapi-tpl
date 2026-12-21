import { beforeEach, describe, expect, it, vi } from 'vitest';

// Mock all heavy dependencies before importing app
const mockReplace = vi.fn();
const mockHistory = {
  location: {
    pathname: '/dashboard/workplace',
    search: '',
    hash: '',
  },
  replace: mockReplace,
};

const mockQueryCurrentUser = vi.fn();

vi.mock('@umijs/max', () => ({
  history: mockHistory,
  Link: ({ children }: any) => children,
}));

vi.mock('@/services/backend', () => ({
  getCurrentAdmin: mockQueryCurrentUser,
  getPublicSettings: vi.fn().mockResolvedValue(undefined),
  adminRequest: vi.fn(),
  getAdminTokens: () => ({ access_token: 'test' }),
  getCurrentAdminMenus: vi.fn(),
}));

vi.mock('@/components', () => ({
  AvatarDropdown: () => null,
  DocLink: () => null,
  ErrorBoundary: ({ children }: any) => children,
  Footer: () => null,
  LangDropdown: () => null,
  OfflineBanner: () => null,
  VersionDropdown: () => null,
}));

vi.mock('@ant-design/pro-components', () => ({
  SettingDrawer: () => null,
}));

vi.mock('./requestErrorConfig', () => ({
  errorConfig: {},
}));

vi.mock('../config/defaultSettings', () => ({
  default: { navTheme: 'light' },
}));

describe('app getInitialState', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockHistory.location = {
      pathname: '/dashboard/workplace',
      search: '',
      hash: '',
    };
  });

  it('should fetch currentUser when not on login page', async () => {
    const { getInitialState } = await import('./app');
    mockQueryCurrentUser.mockResolvedValue({
      name: 'Test User',
      access: 'admin',
    });

    const state = await getInitialState();

    expect(mockQueryCurrentUser).toHaveBeenCalled();
    expect(state.currentUser).toEqual({
      name: 'Test User',
      access: 'admin',
    });
    expect(state.settingDrawerOpen).toBe(false);
    expect(state.fetchUserInfo).toBeDefined();
  });

  it('should redirect to login when currentUser fetch fails (401)', async () => {
    const { getInitialState } = await import('./app');
    mockQueryCurrentUser.mockRejectedValue(new Error('401 Unauthorized'));

    const state = await getInitialState();

    expect(mockReplace).toHaveBeenCalledWith(
      expect.stringContaining('/auth/login?redirect='),
    );
    expect(state.currentUser).toBeUndefined();
  });

  it.each(['/auth/login', '/auth/login/'])(
    'should not redirect or fetch currentUser on %s',
    async (pathname) => {
      const { getInitialState } = await import('./app');
      mockHistory.location = {
        pathname,
        search: '',
        hash: '',
      };

      const state = await getInitialState();

      expect(mockReplace).not.toHaveBeenCalled();
      expect(mockQueryCurrentUser).not.toHaveBeenCalled();
      expect(state.currentUser).toBeUndefined();
      expect(state.fetchUserInfo).toBeDefined();
    },
  );

  it('should encode redirect path correctly on 401', async () => {
    const { getInitialState } = await import('./app');
    mockHistory.location = {
      pathname: '/users/accounts',
      search: '?page=2',
      hash: '#section',
    };
    mockQueryCurrentUser.mockRejectedValue(new Error('401'));

    await getInitialState();

    expect(mockReplace).toHaveBeenCalledWith(
      `/auth/login?redirect=${encodeURIComponent('/users/accounts?page=2#section')}`,
    );
  });

  it('should include default settings in initial state', async () => {
    const { getInitialState } = await import('./app');
    mockQueryCurrentUser.mockResolvedValue({
      name: 'User',
    });

    const state = await getInitialState();

    expect(state.settings).toEqual({ navTheme: 'light' });
  });

  it('fetchUserInfo should return user data on success', async () => {
    const { getInitialState } = await import('./app');
    mockQueryCurrentUser.mockResolvedValue({
      name: 'Fetched User',
      access: 'admin',
    });

    const state = await getInitialState();

    const user = await state.fetchUserInfo?.();
    expect(user).toEqual({ name: 'Fetched User', access: 'admin' });
  });
});

describe('仪表盘路由', () => {
  it('完整和精简布局都以工作台为首页，并兼容原欢迎页书签', async () => {
    const { default: routes } = await import('../config/routes');
    const { default: simple } = await import('../config/routes.simple');
    for (const config of [routes, simple]) {
      for (const path of ['/', '/dashboard', '/welcome']) {
        expect(config.find((item) => item.path === path)).toMatchObject({
          redirect: '/dashboard/workplace',
        });
      }
      for (const name of ['workplace', 'analysis', 'monitor']) {
        if (name !== 'workplace') {
          expect(
            config.some((item) => item.path === `/dashboard/${name}`),
          ).toBe(false);
          continue;
        }
        expect(
          config.find((item) => item.path === `/dashboard/${name}`),
        ).toMatchObject({
          component: `./dashboard/${name}`,
          access: 'canAdmin',
        });
      }
    }
  });
});
