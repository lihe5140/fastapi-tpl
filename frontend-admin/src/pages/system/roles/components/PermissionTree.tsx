import {
  AppstoreOutlined,
  DownOutlined,
  RightOutlined,
  SearchOutlined,
} from '@ant-design/icons';
import { Checkbox, Input, theme } from 'antd';
import { useState } from 'react';
import { menuIcons } from '@/components/menuIcons';

export type MenuGrant = { menu_code: string; actions: string[] };
export type PermissionNode = {
  code: string;
  name: string;
  icon?: string | null;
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
  const { token } = theme.useToken();
  const [searching, setSearching] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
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
  const bulk = (
    items: PermissionNode[],
    all: boolean,
    label?: React.ReactNode,
  ) => {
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
        aria-label={all ? '全选操作' : undefined}
        title={all ? '全选操作' : '选择下级菜单的查看权限'}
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
  const expander = (label: string, folded: boolean, onClick: () => void) => (
    <button
      type="button"
      className="role-tree-expander"
      aria-label={`${folded ? '展开' : '收起'}${label}`}
      aria-expanded={!folded}
      onClick={onClick}
    >
      {folded ? <RightOutlined /> : <DownOutlined />}
    </button>
  );
  const renderNodes = (items: PermissionNode[]): React.ReactNode =>
    items.map((n) => {
      const view = n.actions.find((a) => a.code === 'view');
      const actions = n.actions.filter((a) => a.code !== 'view');
      const granted = selected.get(n.code);
      const folded = !keyword && closed.includes(n.code);
      const label = (
        <span className="role-tree-name">
          {menuIcons[n.icon ?? ''] ?? <AppstoreOutlined />}
          {n.name}
        </span>
      );
      return (
        <div key={n.code} className="role-tree-node">
          <div className="role-tree-row">
            {(actions.length > 0 || n.children.length > 0) && !keyword ? (
              expander(n.name, folded, () =>
                setClosed(
                  folded
                    ? closed.filter((c) => c !== n.code)
                    : [...closed, n.code],
                ),
              )
            ) : (
              <span className="role-tree-spacer" />
            )}
            {view ? (
              <Checkbox
                title="查看"
                disabled={view.disabled}
                checked={granted?.has('view') ?? false}
                onChange={(e) => toggle(n, 'view', e.target.checked)}
              >
                {label}
              </Checkbox>
            ) : (
              bulk(n.children, false, label)
            )}
          </div>
          {!folded && (
            <>
              {view && actions.length > 0 && (
                <div className="role-tree-actions">
                  {actions.map((a) => (
                    <Checkbox
                      key={a.code}
                      disabled={a.disabled || view.disabled}
                      checked={granted?.has(a.code) ?? false}
                      onChange={(e) => toggle(n, a.code, e.target.checked)}
                    >
                      {a.name}
                    </Checkbox>
                  ))}
                </div>
              )}
              {renderNodes(n.children)}
            </>
          )}
        </div>
      );
    });
  return (
    <div
      className="role-tree"
      style={{
        color: token.colorText,
        borderColor: token.colorBorder,
        borderRadius: token.borderRadiusLG,
      }}
    >
      <div
        className="role-tree-header"
        style={{
          borderColor: token.colorBorder,
          background: token.colorBgContainer,
        }}
      >
        {expander('全部', collapsed, () => {
          setCollapsed(!collapsed);
          setClosed([]);
        })}
        {bulk(nodes, true)}
        {searching ? (
          <Input
            autoFocus
            allowClear
            variant="borderless"
            size="small"
            placeholder="搜索菜单或操作"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onBlur={() => {
              if (!search) setSearching(false);
            }}
            onPressEnter={(e) => e.preventDefault()}
          />
        ) : (
          <button
            type="button"
            className="role-tree-search"
            aria-label="搜索菜单或操作"
            onClick={() => {
              setSearching(true);
              setCollapsed(false);
            }}
          >
            <SearchOutlined />
          </button>
        )}
      </div>
      {!collapsed &&
        (visible.length ? (
          renderNodes(visible)
        ) : (
          <div className="role-tree-empty">未找到匹配的菜单</div>
        ))}
    </div>
  );
}
