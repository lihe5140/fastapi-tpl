import type { AffixProps } from 'antd';

export const pageContainerAffixProps: Pick<
  AffixProps,
  'offsetTop' | 'target'
> = {
  offsetTop: 0,
  target: () => {
    if (typeof document === 'undefined') return null;
    return (
      document.querySelector<HTMLElement>('.ant-pro-layout-content') ?? window
    );
  },
};
