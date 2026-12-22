export const endpoint = '/api/v1/admin/users';
export const genders: Record<number, string> = { 0: '未知', 1: '男', 2: '女' };
export const methods: Record<string, string> = {
  email: '邮箱',
  mobile: '手机号',
  refresh_token: '刷新令牌',
};
export const formatTime = (value: unknown) =>
  value ? String(value).replace('T', ' ').slice(0, 19) : '—';
export type User = {
  id: number;
  username: string;
  nickname: string | null;
  avatar: string | null;
  mobile: string | null;
  email: string | null;
  gender: number | null;
  birthday: string | null;
  signature: string | null;
  status: string;
  registered_at: string;
  last_login_at: string | null;
  must_change_password: boolean;
  password_changed_at: string | null;
};

export type Management = {
  remark: string | null;
  disabled_reason: string | null;
  disabled_at: string | null;
  disabled_by: number | null;
};

export type UserAction =
  | { kind: 'create' }
  | { kind: 'disable' | 'reset' | 'remark'; id: number; nickname: string };

export function mayCreateUser(
  enabled: boolean,
  can: (permission: string) => boolean,
) {
  return enabled && can('user.account.create');
}
