import type { ProLayoutProps } from '@ant-design/pro-components';

export function usesBreadcrumbActions(settings?: Partial<ProLayoutProps>) {
  return (
    settings?.layout === 'side' &&
    (settings.siderMenuType ?? settings.menu?.type ?? 'sub') === 'sub'
  );
}

export function isLayoutLocaleEnabled(settings: unknown) {
  return (settings as { locale?: boolean } | undefined)?.locale !== false;
}
