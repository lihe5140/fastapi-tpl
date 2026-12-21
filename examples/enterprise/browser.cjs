// Exercise the compiled page against the upgraded API on loopback.
const assert = require('node:assert/strict');
const path = require('node:path');
const load = require('node:module').createRequire(path.resolve('package.json'));
const { chromium } = load('@playwright/test');
const express = load('express');

async function check() {
  const api = process.argv[2];
  const app = express();
  app.use(express.static('dist'));
  const browser = await chromium.launch();
  const server = app.listen(0, '127.0.0.1');
  try {
    await require('node:events').once(server, 'listening');
    const origin = 'http://127.0.0.1:' + server.address().port;
    for (const username of ['reader', 'writer', 'smoke_owner']) {
      const page = await browser.newPage({ locale: 'zh-CN' });
      page.setDefaultTimeout(12000);
      await page.route(origin + '/api/**', async (route) => {
        const response = await route.fetch({
          url:
            api +
            new URL(route.request().url()).pathname +
            new URL(route.request().url()).search,
        });
        await route.fulfill({ response });
      });
      const login = await page.request.post(api + '/api/v1/admin/auth/login', {
        data: { username, password: username === 'smoke_owner' ? 'Owner-test-only' : 'Changed-test-only' },
      });
      assert.equal(login.status(), 200);
      await page.addInitScript(
        (tokens) => {
          localStorage.setItem(
            'fastapi-template.admin-tokens',
            JSON.stringify(tokens),
          );
        },
        await login.json(),
      );
      if (username === 'smoke_owner') {
        await page.goto(origin + '/assets/');
        await page.getByRole('button', { name: '登记资产' }).click();
        const drawer = page.getByRole('dialog');
        await drawer.getByPlaceholder('请输入资产名称').fill('演练资产');
        await drawer.locator('input#category').click();
        await page.getByText('办公设备', { exact: true }).last().click();
        await drawer.getByRole('button', { name: /保\s*存/ }).click();
        const row = page.getByRole('row').filter({ hasText: '演练资产' });
        await row.getByText('办公设备').waitFor();
        await row.getByText(/编\s*辑/).click();
        await drawer.getByPlaceholder('请输入资产名称').fill('演练资产更新');
        await drawer.getByRole('button', { name: /保\s*存/ }).click();
        await row.getByText('演练资产更新').waitFor();
        const checkbox = row.getByRole('checkbox');
        await checkbox.check();
        assert.equal(await checkbox.isChecked(), true);
        await page.getByRole('button', { name: '批量停用' }).click();
        await page.locator('.ant-popconfirm').getByRole('button', { name: /确\s*定|OK/ }).click();
        await row.locator('a').filter({ hasText: '启用' }).waitFor();
        assert.equal(await checkbox.isChecked(), false);
        await page.close();
        console.log('Asset browser passed');
        continue;
      }
      await page.goto(origin + '/equipment/');
      await page.getByText('WH-001', { exact: true }).first().waitFor();
      const add = page.getByRole('button', { name: '登记设备' });
      if (username === 'reader') {
        assert.equal(await add.count(), 0);
      } else {
        await add.click();
        const drawer = page.getByRole('dialog');
        await drawer.getByLabel('设备编号').fill('WH-001');
        await drawer.getByRole('textbox').nth(1).fill('重复编号');
        const [result] = await Promise.all([
          page.waitForResponse(
            (r) =>
              new URL(r.url()).pathname.endsWith('/equipment') &&
              r.request().method() === 'POST',
          ),
          drawer.getByRole('button', { name: /保\s*存/ }).click(),
        ]);
        assert.equal(result.status(), 409);
        assert.equal(
          await drawer.getByRole('textbox').nth(1).inputValue(),
          '重复编号',
        );
      }
      await page.close();
      console.log('Equipment browser passed', username);
    }
  } finally {
    server.close();
    await browser.close();
  }
}
check().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
