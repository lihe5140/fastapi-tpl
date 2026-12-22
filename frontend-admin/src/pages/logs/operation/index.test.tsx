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
      expect(page.getByText('字段变更').elements()).toHaveLength(0);
    }
    await screen.unmount();
  },
);
