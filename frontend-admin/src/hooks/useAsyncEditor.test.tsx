import { act } from 'react';
import { expect, it, vi } from 'vitest';
import { render } from 'vitest-browser-react';
import { useAsyncEditor } from './useAsyncEditor';

vi.mock('@/services/backend', () => ({ backendError: () => '加载失败' }));

function Editor({ load }: { load: () => Promise<string> }) {
  const { editor, open, drawerProps } = useAsyncEditor<string>();
  return (
    <>
      <button type="button" onClick={() => open('初始', load)}>
        编辑
      </button>
      {drawerProps.open && (
        <>
          <button type="button" onClick={drawerProps.onClose}>
            关闭
          </button>
          {drawerProps.error ? (
            <button type="button" onClick={drawerProps.onRetry}>
              重试
            </button>
          ) : drawerProps.loading ? (
            '加载中'
          ) : (
            <span>{editor}</span>
          )}
        </>
      )}
    </>
  );
}

it('关闭再打开同一记录时，旧请求不能覆盖新数据', async () => {
  let finish!: (value: string) => void;
  const first = new Promise<string>((resolve) => {
    finish = resolve;
  });
  const load = vi
    .fn()
    .mockReturnValueOnce(first)
    .mockResolvedValueOnce('新数据');
  const screen = await render(<Editor load={load} />);
  await screen.getByText('编辑').click();
  await screen.getByText('关闭').click();
  await screen.getByText('编辑').click();
  await expect.element(screen.getByText('新数据')).toBeVisible();
  await act(async () => {
    finish('旧数据');
  });
  await expect.element(screen.getByText('新数据')).toBeVisible();
  await screen.unmount();
});

it('加载失败时可原地重试', async () => {
  const load = vi
    .fn()
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce('重试成功');
  const screen = await render(<Editor load={load} />);
  await screen.getByText('编辑').click();
  await screen.getByText('重试').click();
  await expect.element(screen.getByText('重试成功')).toBeVisible();
  expect(load).toHaveBeenCalledTimes(2);
  await screen.unmount();
});
