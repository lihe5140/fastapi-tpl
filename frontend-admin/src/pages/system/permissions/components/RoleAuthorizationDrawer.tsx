import { Button, Drawer, Form, message, Select, Tabs, Tree } from 'antd';
import type { DataNode } from 'antd/es/tree';
import { type FC, useEffect, useState } from 'react';
import type { AdminPageData, AdminRecord } from '@/components/AdminTable';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';

import { moduleName, type PolicyRecord, permissionKey } from '../permissions';

type PermissionResource = {
  module: string;
  group_name: string;
  method: string;
  path: string;
  name: string;
};

function toMenuTree(items: AdminRecord[]): DataNode[] {
  return items.map((item) => ({
    key: String(item.code ?? ''),
    title: String(item.name ?? item.code ?? ''),
    children: toMenuTree(item.children ?? []),
  }));
}

function toPermissionTree(resources: PermissionResource[]): DataNode[] {
  const modules = new Map<string, Map<string, DataNode[]>>();
  for (const resource of resources) {
    const { module, group_name, method, path, name } = resource;
    const groups = modules.get(module) ?? new Map<string, DataNode[]>();
    const items = groups.get(group_name) ?? [];
    items.push({
      key: permissionKey(method, path),
      title: `${name} · ${method} ${path}`,
    });
    groups.set(group_name, items);
    modules.set(module, groups);
  }
  return Array.from(modules, ([module, groups]) => ({
    key: module,
    title: moduleName(module),
    children: Array.from(groups, ([group, children]) => ({
      key: `${module}:${group}`,
      title: group,
      children,
    })),
  }));
}

type RoleAuthorizationDrawerProps = {
  role?: AdminRecord;
  onClose: () => void;
};

const RoleAuthorizationDrawer: FC<RoleAuthorizationDrawerProps> = ({
  role,
  onClose,
}) => {
  const [loading, setLoading] = useState(false);
  const [loadedRole, setLoadedRole] = useState<AdminRecord>();
  const [saving, setSaving] = useState(false);
  const [accounts, setAccounts] = useState<AdminRecord[]>([]);
  const [menus, setMenus] = useState<AdminRecord[]>([]);
  const [resources, setResources] = useState<PermissionResource[]>([]);
  const [adminIds, setAdminIds] = useState<number[]>([]);
  const [menuCodes, setMenuCodes] = useState<string[]>([]);
  const [permissionKeys, setPermissionKeys] = useState<string[]>([]);
  const roleCode = role?.code ?? '';
  const isSuperAdmin = roleCode === 'super_admin';
  const isDisabled = role?.status !== 'active';

  useEffect(() => {
    if (!role?.id) return;
    let cancelled = false;
    const loadAccounts = async () => {
      const all: AdminRecord[] = [];
      let page = 1;
      let total = 0;
      do {
        const result = await getAdminModuleData<AdminPageData>(
          '/api/v1/admin/accounts',
          { page, page_size: 100 },
        );
        all.push(...result.items);
        total = result.total;
        page += 1;
      } while (all.length < total);
      return all;
    };
    const load = async () => {
      setLoadedRole(undefined);
      setLoading(true);
      try {
        const [allAccounts, allMenus, policies, menuGrants, allResources] =
          await Promise.all([
            loadAccounts(),
            getAdminModuleData<AdminRecord[]>('/api/v1/admin/menus'),
            getAdminModuleData<PolicyRecord[]>('/api/v1/admin/policies'),
            getAdminModuleData<{ menu_codes: string[] }>(
              `/api/v1/admin/roles/${role.id}/menus`,
            ),
            getAdminModuleData<PermissionResource[]>(
              '/api/v1/admin/policy-resources',
            ),
          ]);
        if (cancelled) return;
        setLoadedRole(role);
        setAccounts(allAccounts);
        setMenus(allMenus);
        setResources(allResources);
        setAdminIds(
          policies
            .filter(
              (policy) => policy.ptype === 'g' && policy.values[1] === roleCode,
            )
            .map((policy) => Number(policy.values[0]))
            .filter(Number.isFinite),
        );
        setMenuCodes(menuGrants.menu_codes);
        setPermissionKeys(
          policies
            .filter(
              (policy) =>
                policy.ptype === 'p' &&
                policy.values[0] === roleCode &&
                policy.values[2] !== 'MENU',
            )
            .map((policy) => permissionKey(policy.values[2], policy.values[1])),
        );
      } catch (error) {
        if (!cancelled) message.error(backendError(error));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [role, roleCode]);

  const saveBindings = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      await adminRequest(`/api/v1/admin/roles/${role.id}/bindings`, {
        method: 'PUT',
        data: { admin_ids: adminIds },
      });
      message.success('角色成员已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  const savePermissions = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      const permissions = permissionKeys.map((key) => {
        const [method, path] = JSON.parse(key) as [string, string];
        return { method, path };
      });
      await adminRequest(`/api/v1/admin/roles/${role.id}/permissions`, {
        method: 'PUT',
        data: { permissions },
      });
      message.success('API 权限已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  const saveMenus = async () => {
    if (!role?.id) return;
    setSaving(true);
    try {
      await adminRequest(`/api/v1/admin/roles/${role.id}/menus`, {
        method: 'PUT',
        data: { menu_codes: menuCodes },
      });
      message.success('菜单权限已更新。');
    } catch (error) {
      message.error(backendError(error));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Drawer
      open={Boolean(role)}
      title={`角色授权：${String(role?.name ?? '')}`}
      size="min(760px, 100vw)"
      loading={loading}
      destroyOnHidden
      onClose={onClose}
    >
      {role && role === loadedRole && (
        <Tabs
          items={[
            {
              key: 'members',
              label: '管理员成员',
              children: (
                <>
                  <Form layout="vertical">
                    <Form.Item label="选择该角色的管理员账号">
                      <Select
                        mode="multiple"
                        showSearch
                        optionFilterProp="label"
                        loading={loading}
                        disabled={loading || isDisabled}
                        value={adminIds}
                        onChange={(values: number[]) => setAdminIds(values)}
                        options={accounts.map((account) => ({
                          label: `${String(account.username)}${account.status === 'disabled' ? '（已停用）' : ''}`,
                          value: Number(account.id),
                          disabled: account.status !== 'active',
                        }))}
                      />
                    </Form.Item>
                  </Form>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled}
                    onClick={() => void saveBindings()}
                  >
                    保存成员
                  </Button>
                </>
              ),
            },
            {
              key: 'apis',
              label: 'API 权限',
              disabled: isSuperAdmin,
              children: (
                <>
                  {isSuperAdmin && <p>超级管理员内置策略不可修改。</p>}
                  <Form layout="vertical">
                    <Form.Item label="允许访问的 API（按请求方法和路径区分）">
                      {!loading && (
                        <Tree
                          checkable
                          selectable={false}
                          defaultExpandAll
                          height={420}
                          disabled={saving || isDisabled || isSuperAdmin}
                          checkedKeys={permissionKeys}
                          treeData={toPermissionTree(resources)}
                          onCheck={(checked) => {
                            const keys = new Set(
                              Array.isArray(checked)
                                ? checked
                                : checked.checked,
                            );
                            setPermissionKeys(
                              resources
                                .map((r) => permissionKey(r.method, r.path))
                                .filter((k) => keys.has(k)),
                            );
                          }}
                        />
                      )}
                    </Form.Item>
                  </Form>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled || isSuperAdmin}
                    onClick={() => void savePermissions()}
                  >
                    保存 API 权限
                  </Button>
                </>
              ),
            },
            {
              key: 'menus',
              label: '菜单权限',
              disabled: isSuperAdmin,
              children: (
                <>
                  {isSuperAdmin && <p>超级管理员内置菜单授权不可修改。</p>}
                  <div
                    style={{
                      maxHeight: 420,
                      overflow: 'auto',
                      marginBottom: 16,
                    }}
                  >
                    <Tree
                      checkable
                      defaultExpandAll
                      disabled={loading || isDisabled || isSuperAdmin}
                      checkedKeys={menuCodes}
                      treeData={toMenuTree(menus)}
                      onCheck={(checked) => {
                        setMenuCodes(
                          Array.isArray(checked)
                            ? checked.map(String)
                            : checked.checked.map(String),
                        );
                      }}
                    />
                  </div>
                  <Button
                    type="primary"
                    loading={saving}
                    disabled={loading || isDisabled || isSuperAdmin}
                    onClick={() => void saveMenus()}
                  >
                    保存菜单权限
                  </Button>
                </>
              ),
            },
          ]}
        />
      )}
    </Drawer>
  );
};

export default RoleAuthorizationDrawer;
