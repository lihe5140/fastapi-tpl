import { Card, Input, Tree, TreeSelect } from 'antd';
import { type Key, useState } from 'react';
import {
  type DepartmentOption,
  departmentNodes,
} from '@/components/DepartmentTreeSelect';
import { TreeSkeleton } from '@/components/Skeleton';
import './DepartmentFilter.css';

type Node = { key: number; title: string; children: Node[] };

function filterNodes(
  rows: ReturnType<typeof departmentNodes>,
  keyword: string,
): Node[] {
  return rows.flatMap(({ value, title, children }) => {
    const matches = title.toLowerCase().includes(keyword);
    const nested = filterNodes(children ?? [], matches ? '' : keyword);
    return matches || nested.length
      ? [{ key: value, title, children: nested }]
      : [];
  });
}

function branches(nodes: Node[]): number[] {
  return nodes.flatMap((node) =>
    node.children.length ? [node.key, ...branches(node.children)] : [],
  );
}

export default function DepartmentFilter({
  rows,
  value,
  onChange,
}: {
  rows?: DepartmentOption[];
  value?: number;
  onChange: (id?: number) => void;
}) {
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState<Key[]>();
  const options = [
    { value: 0, title: '未分配' },
    ...departmentNodes(rows ?? [], true),
  ];
  const keyword = search.trim().toLowerCase();
  const nodes = filterNodes(options, keyword);
  return (
    <aside className="account-departments" aria-label="按部门筛选">
      <Card size="small" className="account-departments-card">
        <Input.Search
          placeholder="搜索部门"
          allowClear
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setExpanded(undefined);
          }}
        />
        <div className="account-departments-tree">
          {!rows ? (
            <TreeSkeleton />
          ) : (
            <Tree
              blockNode
              treeData={[
                { key: -1, title: '全部部门', children: [] },
                ...nodes,
              ]}
              selectedKeys={[value ?? -1]}
              expandedKeys={expanded ?? branches(nodes)}
              onExpand={(keys) => setExpanded(keys)}
              onSelect={([key]) => {
                if (typeof key === 'number' && key >= 0) onChange(key);
                else {
                  setSearch('');
                  setExpanded(undefined);
                  onChange(undefined);
                }
              }}
            />
          )}
          {rows && keyword && !nodes.length && (
            <div className="account-departments-empty">未找到匹配部门</div>
          )}
        </div>
      </Card>
      <TreeSelect<number>
        className="account-departments-select"
        disabled={!rows}
        treeData={options}
        value={value}
        allowClear
        treeDefaultExpandAll
        showSearch={{ treeNodeFilterProp: 'title' }}
        placeholder="全部部门"
        onChange={onChange}
      />
    </aside>
  );
}
