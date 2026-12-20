import { expect, it, vi } from 'vitest';
import { render } from 'vitest-browser-react';
import { adminRequest } from '@/services/backend';
import { DictTag, fetchDictionaries, refreshDictionary } from './index';

vi.mock('@/services/backend', () => ({
  adminRequest: vi.fn(),
  backendError: () => '加载失败',
}));

it('同一字典合并并发查询，保留整数零并在变更时刷新', async () => {
  const request = vi.mocked(adminRequest);
  request
    .mockResolvedValueOnce([{ value: 0, label: '未知' }])
    .mockResolvedValueOnce([{ value: 0, label: '未填写' }]);
  const screen = await render(
    <>
      <DictTag code="example" value={0} />
      <DictTag code="example" value="0" />
    </>,
  );
  await expect.element(screen.getByText('未知')).toBeVisible();
  await expect.element(screen.getByText('0', { exact: true })).toBeVisible();
  expect(request).toHaveBeenCalledTimes(1);
  refreshDictionary('example');
  await expect.element(screen.getByText('未填写')).toBeVisible();
  expect(request).toHaveBeenCalledTimes(2);
  await screen.unmount();
});

it('批量查询使用单个授权接口', async () => {
  const result = { example: [], another: [] };
  vi.mocked(adminRequest).mockResolvedValueOnce(result);
  expect(await fetchDictionaries(['example', 'another'])).toEqual(result);
  expect(adminRequest).toHaveBeenLastCalledWith(
    '/api/v1/admin/dictionaries/batch',
    { method: 'POST', data: { codes: ['example', 'another'] } },
  );
});
