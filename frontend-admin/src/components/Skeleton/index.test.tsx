import { act } from 'react';
import { expect, it, vi } from 'vitest';
import { render } from 'vitest-browser-react';
import { TableSkeleton } from './index';

it('表格首屏延迟 200ms，结束时立即卸载，短请求不显示骨架', async () => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
  try {
    const screen = await render(<TableSkeleton />);
    const rows = () =>
      document.querySelectorAll(
        '.placeholder-table > div > div:first-child li',
      );
    await act(async () => {
      vi.advanceTimersByTime(199);
    });
    expect(rows()).toHaveLength(0);
    await screen.unmount();
    await act(async () => {
      vi.advanceTimersByTime(1);
    });
    expect(rows()).toHaveLength(0);

    const slow = await render(<TableSkeleton />);
    await act(async () => {
      vi.advanceTimersByTime(200);
    });
    expect(rows()).toHaveLength(8);
    await slow.unmount();
    expect(rows()).toHaveLength(0);
  } finally {
    vi.useRealTimers();
  }
});
