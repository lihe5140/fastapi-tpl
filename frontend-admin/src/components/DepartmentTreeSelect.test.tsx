import { describe, expect, it } from 'vitest';
import { type DepartmentOption, departmentNodes } from './DepartmentTreeSelect';

const rows: DepartmentOption[] = [
  {
    id: 1,
    name: '研发中心',
    status: 'active',
    children: [
      { id: 2, name: '设计组', status: 'disabled', children: [] },
      { id: 3, name: '产品组', status: 'active', children: [] },
    ],
  },
];
describe('部门选项', () => {
  it('编辑上级时排除当前子树，其他分支仍可见', () => {
    expect(departmentNodes(rows, false, 1)).toEqual([]);
    expect(
      departmentNodes(rows, false, 2)[0].children?.map((c) => c.value),
    ).toEqual([3]);
  });
  it('停用部门可搜索，不可重新分配', () => {
    expect(departmentNodes(rows)[0].children?.[0]).toMatchObject({
      disabled: true,
      title: '设计组（已停用）',
    });
    expect(departmentNodes(rows, true)[0].children?.[0].disabled).toBe(false);
  });
});
