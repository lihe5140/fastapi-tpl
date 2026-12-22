import type { ReactNode } from 'react';
import { expect, it, vi } from 'vitest';
import { page } from 'vitest/browser';
import { render } from 'vitest-browser-react';
import OperationLogs from './index';

const { read, can } = vi.hoisted(() => ({ read: vi.fn(), can: vi.fn() }));
vi.mock('@/services/backend', () => ({
  getAdminModuleData: read,
  backendError: () => '加载失败',
}));
vi.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can }) }));
vi.mock('@/components/AdminTable', () => ({
  default: ({
    columns,
    children,
  }: {
    columns: {
      key?: string;
      render: (text: string, record: { id: number }) => ReactNode;
    }[];
    children: ReactNode;
  }) => (
    <>
      {columns.find((col) => col.key === 'detail')?.render('', { id: 17 })}
      {children}
    </>
  ),
}));

it('只有列表权限时不显示详情入口', async () => {
  can.mockReturnValue(false);
  const screen = await render(<OperationLogs />);
  expect(screen.getByText('详情').elements()).toHaveLength(0);
  await screen.unmount();
});

it.each([false, true])(
  '按授权请求并展示变更记录，载荷权限 %s',
  async (allowed) => {
    can.mockImplementation(
      (code: string) => allowed || code.endsWith('.detail'),
    );
    read
      .mockReset()
      .mockResolvedValueOnce({
        request_id: 'audit-17',
        result: 'success',
        created_at: '2026-12-22T09:00:00+08:00',
      })
      .mockResolvedValueOnce({
        request_body: { name: '新名称' },
        changes: { before: { name: '旧名称' }, after: { name: '新名称' } },
      });
    const screen = await render(<OperationLogs />);
    await screen.getByText('详情').click();
    await expect.element(page.getByText('audit-17')).toBeVisible();
    expect(read).toHaveBeenCalledTimes(allowed ? 2 : 1);
    if (allowed) {
      expect(read).toHaveBeenLastCalledWith(
        '/api/v1/admin/logs/operation/17/payload',
      );
      await expect.element(page.getByText('旧名称')).toBeVisible();
    } else {
      expect(page.getByText('操作对象联系方式').elements()).toHaveLength(0);
      expect(page.getByText('字段变更').elements()).toHaveLength(0);
    }
    await screen.unmount();
  },
);

it('按操作对象展示提交的手机号和仅在变更中记录的邮箱', async () => {
  can.mockReturnValue(true);
  read
    .mockReset()
    .mockResolvedValueOnce({
      username: 'admin',
      request_id: 'audit-18',
      result: 'success',
      created_at: '2026-12-22T09:00:00+08:00',
    })
    .mockResolvedValueOnce({
      request_body: { mobile: '138****5678' },
      changes: {
        before: { email: 'a****z@example.com' },
        after: { email: null },
      },
    });
  const screen = await render(<OperationLogs />);
  await screen.getByText('详情').click();
  await expect.element(page.getByText('操作对象联系方式')).toBeVisible();
  await expect.element(page.getByText('手机号', { exact: true })).toBeVisible();
  await expect
    .element(page.getByText('138****5678', { exact: true }))
    .toBeVisible();
  await expect
    .element(page.getByText('a****z@example.com → 已清空'))
    .toBeVisible();
  await screen.unmount();
});

it('部门编辑显示联系电话、邮箱的请求载荷与变更前后值', async () => {
  can.mockReturnValue(true);
  const before = { phone: '138****5678', email: 'ab****gh@example.com' };
  const after = { phone: '139****0055', email: 'te****rk@example.com' };
  read
    .mockReset()
    .mockResolvedValueOnce({
      module: 'department',
      request_method: 'PATCH',
      request_path: '/api/v1/admin/departments/2',
      request_id: 'dept-2',
      result: 'success',
      created_at: '2026-12-22T09:00:00+08:00',
    })
    .mockResolvedValueOnce({ request_body: after, changes: { before, after } });
  const screen = await render(<OperationLogs />);
  await screen.getByText('详情').click();
  await expect
    .element(page.getByText('138****5678 → 139****0055'))
    .toBeVisible();
  await expect
    .element(page.getByText('ab****gh@example.com → te****rk@example.com'))
    .toBeVisible();
  await expect
    .element(page.getByText('"phone": "139****0055"', { exact: false }))
    .toBeVisible();
  await expect
    .element(
      page.getByRole('row', { name: '联系电话 138****5678 139****0055' }),
    )
    .toBeVisible();
  await expect
    .element(
      page.getByRole('row', {
        name: '邮箱 ab****gh@example.com te****rk@example.com',
      }),
    )
    .toBeVisible();
  await screen.unmount();
});
