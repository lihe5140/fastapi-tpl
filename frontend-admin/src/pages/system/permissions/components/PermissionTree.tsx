import { Button, Checkbox, Input, Space } from 'antd';
import { useState } from 'react';

export type MenuGrant = { menu_code: string; actions: string[] };
export type PermissionNode = {
  code: string;
  name: string;
  actions: {
    code: string;
    name: string;
    disabled: boolean;
    requires: string[];
  }[];
  children: PermissionNode[];
};

function pages(nodes: PermissionNode[]): PermissionNode[] {
  return nodes.flatMap((n) => [
    ...(n.actions.length ? [n] : []),
    ...pages(n.children),
  ]);
}

export default function PermissionTree({
  nodes,
  value = [],
  onChange,
}: {
  nodes: PermissionNode[];
  value?: MenuGrant[];
  onChange?: (value: MenuGrant[]) => void;
}) {
  const [search, setSearch] = useState('');
  const [closed, setClosed] = useState<string[]>([]);
  const selected = new Map(value.map((g) => [g.menu_code, new Set(g.actions)]));
  const emit = () =>
    onChange?.(
      Array.from(selected, ([menu_code, actions]) => ({
        menu_code,
        actions: Array.from(actions),
      })).filter((g) => g.actions.length),
    );
  const toggle = (node: PermissionNode, action: string, checked: boolean) => {
    const actions = selected.get(node.code) ?? new Set<string>();
    if (checked) {
      for (const required of node.actions.find((a) => a.code === action)
        ?.requires ?? [])
        actions.add(required);
      actions.add(action);
    } else if (action === 'view') actions.clear();
    else {
      actions.delete(action);
      for (const other of node.actions)
        if (other.requires.includes(action)) actions.delete(other.code);
    }
    selected.set(node.code, actions);
    emit();
  };
  const keyword = search.trim().toLowerCase();
  const filter = (items: PermissionNode[]): PermissionNode[] =>
    items.flatMap((n) => {
      if (
        !keyword ||
        [n.name, n.code, ...n.actions.map((a) => a.name)].some((v) =>
          v.toLowerCase().includes(keyword),
        )
      )
        return [n];
      const children = filter(n.children);
      return children.length ? [{ ...n, children }] : [];
    });
  const visible = filter(nodes);
  const bulk = (items: PermissionNode[], all: boolean, label: string) => {
    const eligible = pages(items).filter((n) =>
      n.actions.some((a) => a.code === 'view' && !a.disabled),
    );
    const choices = eligible.flatMap((n) =>
      n.actions
        .filter((a) => !a.disabled && (all || a.code === 'view'))
        .map((a) => ({ node: n.code, action: a.code })),
    );
    const count = choices.filter((c) =>
      selected.get(c.node)?.has(c.action),
    ).length;
    return (
      <Checkbox
        disabled={!choices.length}
        checked={count > 0 && count === choices.length}
        indeterminate={count > 0 && count < choices.length}
        onChange={(e) => {
          for (const n of eligible) {
            if (!e.target.checked) selected.delete(n.code);
            else if (all)
              selected.set(
                n.code,
                new Set(
                  n.actions.filter((a) => !a.disabled).map((a) => a.code),
                ),
              );
            else
              selected.set(
                n.code,
                new Set([...(selected.get(n.code) ?? []), 'view']),
              );
          }
          emit();
        }}
      >
        {label}
      </Checkbox>
    );
  };
  const renderNodes = (items: PermissionNode[], depth = 0): React.ReactNode =>
    items.map((n) => {
      const collapsed = !keyword && closed.includes(n.code);
      const view = n.actions.find((a) => a.code === 'view');
      const granted = selected.get(n.code);
      return (
        <div key={n.code} style={{ paddingInlineStart: depth ? 18 : 0 }}>
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: 8,
              padding: '10px 0',
              borderBottom: '1px solid rgba(128,128,128,.15)',
              alignItems: 'center',
            }}
          >
            {n.children.length > 0 && (
              <Button
                type="text"
                size="small"
                disabled={!!keyword}
                aria-label={collapsed ? '展开' : '折叠'}
                onClick={() =>
                  setClosed(
                    collapsed
                      ? closed.filter((c) => c !== n.code)
                      : [...closed, n.code],
                  )
                }
              >
                {collapsed ? '▸' : '▾'}
              </Button>
            )}
            {view ? (
              <>
                <Checkbox
                  style={{ minWidth: 120 }}
                  disabled={view.disabled}
                  checked={granted?.has('view') ?? false}
                  onChange={(e) => toggle(n, 'view', e.target.checked)}
                >
                  {n.name}
                </Checkbox>
                <Space wrap>
                  {n.actions.map((a) => (
                    <Checkbox
                      key={a.code}
                      disabled={a.disabled || view.disabled}
                      checked={granted?.has(a.code) ?? false}
                      onChange={(e) => toggle(n, a.code, e.target.checked)}
                    >
                      {a.name}
                    </Checkbox>
                  ))}
                </Space>
              </>
            ) : (
              bulk(n.children, false, n.name)
            )}
          </div>
          {!collapsed && renderNodes(n.children, depth + 1)}
        </div>
      );
    });
  return (
    <div>
      <Space wrap>
        <Input
          allowClear
          placeholder="搜索菜单或操作"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {!keyword && bulk(visible, true, '全选操作')}
        <Button
          type="link"
          disabled={!!keyword}
          onClick={() =>
            setClosed(closed.length ? [] : nodes.map((n) => n.code))
          }
        >
          {closed.length ? '展开全部' : '收起全部'}
        </Button>
      </Space>
      <div style={{ fontSize: 12, opacity: 0.7, marginTop: 8 }}>
        勾选菜单或目录仅授予查看权限。选择操作会自动勾选查看，取消查看会清除该菜单的操作。新增账号需要分配角色，两项会联动。
      </div>
      {visible.length ? renderNodes(visible) : <p>未找到匹配的菜单</p>}
    </div>
  );
}
