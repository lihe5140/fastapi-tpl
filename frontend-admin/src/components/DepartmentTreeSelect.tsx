import { TreeSelect, type TreeSelectProps } from 'antd';

export type DepartmentOption = {
  id: number;
  name: string;
  status: 'active' | 'disabled';
  children: DepartmentOption[];
};
type Node = {
  value: number;
  title: string;
  disabled?: boolean;
  children?: Node[];
};

export function departmentNodes(
  rows: DepartmentOption[],
  filter = false,

  exclude?: number,
): Node[] {
  return rows
    .filter((row) => row.id !== exclude)
    .map((row) => ({
      value: row.id,
      title: row.name + (row.status === 'disabled' ? '（已停用）' : ''),
      disabled: !filter && row.status === 'disabled',
      children: departmentNodes(row.children, filter, exclude),
    }));
}

export default function DepartmentTreeSelect({
  rows,
  exclude,
  ...props
}: {
  rows: DepartmentOption[];
  exclude?: number;
} & TreeSelectProps<number>) {
  const treeData = departmentNodes(rows, false, exclude);
  return (
    <TreeSelect<number>
      allowClear
      showSearch={{ treeNodeFilterProp: 'title' }}
      treeDefaultExpandAll
      placeholder="请选择部门"
      {...props}
      treeData={treeData}
    />
  );
}
