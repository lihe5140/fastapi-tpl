import { describe, expect, it, vi } from 'vitest';
import { backendError } from './backend';

vi.mock('@umijs/max', () => ({ history: {}, request: vi.fn() }));

describe('接口错误显示', () => {
  const show = (data: unknown) => backendError({ response: { data } });
  it('优先显示统一提示，兼容旧版字符串详情', () => {
    expect(show({ message: '无权操作', detail: 'Permission denied' })).toBe(
      '无权操作',
    );
    expect(show({ detail: '旧版提示' })).toBe('旧版提示');
    expect(show({ detail: [{ msg: '原始内容' }] })).not.toContain('原始内容');
  });
  it('内部错误仅显示追踪编号', () => {
    const result = show({
      code: 'INTERNAL_ERROR',
      request_id: 'trace-123',
      message: '内部细节',
    });
    expect(result).toContain('trace-123');
    expect(result).not.toContain('内部细节');
  });
});
