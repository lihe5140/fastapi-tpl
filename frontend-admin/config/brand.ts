// Umi exposes UMI_APP_* values at build time. Keep deployment overrides outside the template.
export const brand = {
  name: process.env.UMI_APP_BRAND_NAME || '企业管理后台',
  logo: process.env.UMI_APP_BRAND_LOGO || '/logo.svg',
  loginTitle:
    process.env.UMI_APP_LOGIN_TITLE ||
    process.env.UMI_APP_BRAND_NAME ||
    '企业管理后台',
};
