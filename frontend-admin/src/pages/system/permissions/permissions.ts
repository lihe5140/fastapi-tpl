export function moduleName(module: string) {
  return (
    ({ system: '系统管理', assets: '资产管理' } as Record<string, string>)[
      module
    ] ?? module
  );
}
