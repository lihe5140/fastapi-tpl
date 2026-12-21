import { expect, test } from '@playwright/test';

test.beforeEach(async ({ page }) => {
  await page.route('**/api/v1/public/settings', (route) =>
    route.fulfill({ json: { system_name: '企业管理后台' } }),
  );
  await page.route('**/api/v1/admin/auth/login', (route) =>
    route.fulfill({ json: { access_token: 'test', refresh_token: 'test' } }),
  );
  await page.route('**/api/v1/admin/menus/current', (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route('**/api/v1/admin/auth/profile', (route) =>
    route.fulfill({ json: { username: 'operator', role_name: '普通管理员' } }),
  );
});

for (const [entry, target, changePassword] of [
  ['/auth/login', '/dashboard/workplace', false],
  [
    '/user/login?redirect=%2Faccount%2Fprofile%3Ftab%3Dpassword',
    '/auth/profile?tab=password',
    false,
  ],
  ['/auth/login?redirect=%2Fsystem%2Froles', '/auth/password', true],
] as const) {
  test(`登录后从 ${entry} 到 ${target}`, async ({ page }) => {
    await page.route('**/api/v1/admin/auth/me', (route) =>
      route.fulfill({
        json: {
          id: 1,
          username: 'operator',
          permissions: [],
          must_change_password: changePassword,
        },
      }),
    );
    await page.goto(entry);
    await expect(page).toHaveURL(
      (url) => url.pathname.replace(/\/$/, '') === '/auth/login',
    );
    await page.getByPlaceholder('管理员账号').fill('operator');
    await page.getByPlaceholder('密码', { exact: true }).fill('test-password');
    await page.getByRole('button', { name: /登\s*录/ }).click();
    await expect(page).toHaveURL(
      (url) => url.pathname.replace(/\/$/, '') + url.search === target,
    );
    if (target === '/dashboard/workplace') {
      await expect(page.getByText('暂无已授权的业务菜单')).toBeVisible();
      await expect(page.getByText('最新动态')).toHaveCount(0);
    }
  });
}
