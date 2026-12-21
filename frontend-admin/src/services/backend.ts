import { loginPath } from '@root/config/routes/paths';
import { history, request } from '@umijs/max';
import type { RequestOptions } from '@@/plugin-request/request';

const TOKEN_STORAGE_KEY = 'fastapi-template.admin-tokens';

export type AdminTokens = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
};

export type AdminUser = {
  real_name?: string | null;
  avatar?: string | null;
  id: number;
  username: string;
  email: string | null;
  mobile: string | null;
  status: string;
  must_change_password?: boolean;
  permissions?: string[];
  last_login_at: string | null;
  name: string;
  access: 'admin';
};

export type BackendMenu = {
  code: string;
  name: string;
  path?: string | null;
  icon?: string | null;
  target?: string | null;
  hideChildrenInMenu?: boolean;
  flatMenu?: boolean;
  hideInBreadcrumb?: boolean;
  children?: BackendMenu[];
};

type BackendRequestOptions = Omit<RequestOptions, 'headers'> & {
  headers?: Record<string, string>;
};

let refreshInProgress: Promise<AdminTokens | undefined> | undefined;

export function getAdminTokens(): AdminTokens | undefined {
  if (typeof window === 'undefined') return undefined;
  const stored = window.localStorage.getItem(TOKEN_STORAGE_KEY);
  if (!stored) return undefined;

  try {
    return JSON.parse(stored) as AdminTokens;
  } catch {
    clearAdminTokens();
    return undefined;
  }
}

export function saveAdminTokens(tokens: AdminTokens): void {
  window.localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens));
}

export function clearAdminTokens(): void {
  if (typeof window !== 'undefined') {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function refreshAdminTokens(): Promise<AdminTokens | undefined> {
  if (refreshInProgress) return refreshInProgress;
  const currentTokens = getAdminTokens();
  if (!currentTokens?.refresh_token) return undefined;

  refreshInProgress = request<AdminTokens>('/api/v1/admin/auth/refresh', {
    method: 'POST',
    data: { refresh_token: currentTokens.refresh_token },
    skipErrorHandler: true,
  } as RequestOptions)
    .then((tokens) => {
      saveAdminTokens(tokens);
      return tokens;
    })
    .catch(() => {
      clearAdminTokens();
      return undefined;
    })
    .finally(() => {
      refreshInProgress = undefined;
    });
  return refreshInProgress;
}

async function requestBackend<T>(
  url: string,
  options: BackendRequestOptions = {},
  retryAfterRefresh = true,
): Promise<T> {
  const tokens = getAdminTokens();
  const headers = {
    ...options.headers,
    ...(tokens?.access_token
      ? { Authorization: `Bearer ${tokens.access_token}` }
      : {}),
  };

  try {
    return await request<T>(url, {
      ...options,
      headers,
      skipErrorHandler: true,
    });
  } catch (error) {
    const status = (error as { response?: { status?: number } }).response
      ?.status;
    const isAuthenticationEndpoint =
      url.endsWith('/auth/login') ||
      url.endsWith('/auth/refresh') ||
      url.endsWith('/auth/logout');
    const unauthorized = status === 401 && !isAuthenticationEndpoint;
    if (unauthorized && retryAfterRefresh && (await refreshAdminTokens())) {
      return requestBackend<T>(url, options, false);
    }
    if (unauthorized && typeof window !== 'undefined') {
      clearAdminTokens();
      const { pathname, search, hash } = history.location;
      const redirect = encodeURIComponent(pathname + search + hash);
      window.location.replace(`${loginPath}?redirect=${redirect}`);
    }
    throw error;
  }
}

export async function loginAdmin(
  username: string,
  password: string,
): Promise<AdminTokens> {
  const tokens = await request<AdminTokens>('/api/v1/admin/auth/login', {
    method: 'POST',
    data: { username, password },
    skipErrorHandler: true,
  });
  saveAdminTokens(tokens);
  return tokens;
}

export type PublicSettings = {
  system_name: string;
  login_title: string;
  login_description: string;
  footer_enabled: boolean;
  copyright: string;
  icp_number: string;
  police_number: string;
};

export function getPublicSettings() {
  return request<PublicSettings>('/api/v1/public/settings', {
    method: 'GET',
    timeout: 3000,
    skipErrorHandler: true,
  });
}

export async function getCurrentAdmin(): Promise<AdminUser> {
  const admin = await requestBackend<Omit<AdminUser, 'name' | 'access'>>(
    '/api/v1/admin/auth/me',
  );
  return { ...admin, name: admin.real_name || admin.username, access: 'admin' };
}

export async function getCurrentAdminMenus(): Promise<BackendMenu[]> {
  return requestBackend<BackendMenu[]>('/api/v1/admin/menus/current');
}

export async function logoutAdmin(): Promise<void> {
  const tokens = getAdminTokens();
  try {
    if (tokens) {
      await requestBackend<void>('/api/v1/admin/auth/logout', {
        method: 'POST',
        data: { refresh_token: tokens.refresh_token },
      });
    }
  } finally {
    clearAdminTokens();
  }
}

export async function getAdminModuleData<T>(
  url: string,
  params?: Record<string, string | number>,
): Promise<T> {
  return requestBackend<T>(url, { method: 'GET', params });
}

export async function adminRequest<T>(
  url: string,
  options: BackendRequestOptions,
): Promise<T> {
  return requestBackend<T>(url, options);
}

export function backendError(error: unknown): string {
  const data = (
    error as {
      response?: {
        data?: {
          detail?: unknown;
          message?: unknown;
          request_id?: string;
          code?: string;
        };
      };
    }
  ).response?.data;
  if (data?.code === 'INTERNAL_ERROR')
    return data.request_id
      ? `服务器异常，请提供请求编号 ${data.request_id}`
      : '服务器异常，请稍后重试';
  if (typeof data?.message === 'string' && data.message) return data.message;
  const detail = data?.detail;
  return typeof detail === 'string' ? detail : '操作失败，请稍后重试。';
}
