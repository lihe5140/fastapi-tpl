import { Form } from 'antd';
import { expect, it, vi } from 'vitest';
import { page } from 'vitest/browser';
import { render } from 'vitest-browser-react';
import MenuFields from './MenuFields';

vi.mock('@/components/IconPicker', () => ({ default: () => null }));

async function choose(path: string) {
  await page.getByLabelText('路由地址').click();
  await page.getByLabelText('路由地址').fill(path);
  await page.getByText(path, { exact: true }).last().click();
}

it('新增菜单跟随路由，手动调整后保留编码', async () => {
  await render(
    <Form initialValues={{ menu_type: 'menu' }}>
      <MenuFields records={[]} codes={new Set()} />
    </Form>,
  );
  const code = page.getByLabelText('菜单编码');
  await choose('/system/accounts');
  await expect.element(code).toHaveValue('system.accounts');
  await choose('/system/roles');
  await expect.element(code).toHaveValue('system.roles');
  await page.getByText('外链', { exact: true }).click();
  await expect.element(code).toHaveValue('');
  await page.getByText('菜单', { exact: true }).click();
  await code.fill('custom.role');
  await choose('/system/menus');
  await expect.element(code).toHaveValue('custom.role');
});

it('编辑菜单切换路径时保持已有编码', async () => {
  const record = {
    id: 10,
    code: 'company.users',
    menu_type: 'menu',
    path: '/system/accounts',
  };
  await render(
    <Form initialValues={record}>
      <MenuFields record={record} records={[]} codes={new Set([record.code])} />
    </Form>,
  );
  await choose('/system/roles');
  await expect
    .element(page.getByLabelText('菜单编码'))
    .toHaveValue(record.code);
});
