import { useModel } from '@umijs/max';

export function usePermissions() {
  const { initialState } = useModel('@@initialState');
  const user = initialState?.currentUser;
  return {
    can: (code: string) => user?.permissions?.includes(code) === true,
    accountId: user?.id,
  };
}
