import { expect, it } from 'vitest';
import { mayCreateUser } from './model';

it('新增用户需要独立开关和新增权限同时满足', () => {
  for (const enabled of [false, true]) {
    expect(mayCreateUser(enabled, () => false)).toBe(false);
    expect(mayCreateUser(enabled, (key) => key === 'user.account.create')).toBe(
      enabled,
    );
    expect(mayCreateUser(enabled, (key) => key === 'user.account.list')).toBe(
      false,
    );
  }
});
