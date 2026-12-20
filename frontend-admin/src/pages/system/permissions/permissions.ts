export type PolicyRecord = {
  ptype: string;
  values: string[];
};

export function permissionKey(method: string, path: string) {
  return JSON.stringify([method, path.replace(/\{([^}]+)\}/g, ':$1')]);
}

export function moduleName(module: string) {
  return (
    ({ system: '系统管理', assets: '资产管理' } as Record<string, string>)[
      module
    ] ?? module
  );
}
