import { LinkOutlined } from '@ant-design/icons';
import packageJson from '@root/package.json';
import { Divider } from 'antd';
import { createStyles } from 'antd-style';
import React from 'react';

import type { PublicSettings } from '@/services/backend';
import { brand } from '../../../config/brand';

const getRepoUrl = () => {
  if (!packageJson.repository) return undefined;
  const repo =
    typeof packageJson.repository === 'string'
      ? packageJson.repository
      : (packageJson.repository as { url: string }).url;
  return repo.replace(/^git\+/, '').replace(/\.git$/, '');
};

const REPO_URL = getRepoUrl();

const useStyles = createStyles(({ token, css }) => ({
  footer: css`
    padding: 16px 24px;
    text-align: center;
    color: ${token.colorTextDescription};
    font-size: ${token.fontSizeSM}px;
    line-height: ${token.lineHeight};
    background: transparent;
  `,
  copyright: css`
    margin-bottom: 6px;
  `,
  link: css`
    color: ${token.colorTextDescription};
    text-decoration: none;
    transition: color ${token.motionDurationMid};

    &:hover {
      color: ${token.colorText};
    }
  `,
  meta: css`
    display: flex;
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
    gap: 6px 12px;
    font-family: ${token.fontFamilyCode};
    font-size: ${token.fontSizeSM - 1}px;
  `,
  group: css`
    display: inline-flex;
    align-items: center;
    gap: 4px;
  `,
  label: css`
    color: ${token.colorTextQuaternary};
  `,
  divider: css`
    display: inline-block;
    vertical-align: middle;
  `,
}));

const Footer: React.FC<{ config?: PublicSettings }> = ({ config }) => {
  const { styles } = useStyles();
  const year = new Date().getFullYear();

  return (
    <div className={styles.footer}>
      <div className={styles.copyright}>
        {config?.copyright || `${config?.system_name || brand.name} © ${year}`}
        {config?.icp_number && <span> · {config.icp_number}</span>}
        {config?.police_number && <span> · {config.police_number}</span>}
      </div>
      <div className={styles.meta}>
        <span className={styles.group}>
          <span className={styles.label}>模板版本</span>
          <span>{__APP_VERSION__}</span>
        </span>
        <Divider orientation="vertical" className={styles.divider} />
        {REPO_URL && (
          <a
            className={styles.link}
            href={REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
          >
            <LinkOutlined style={{ marginRight: 4 }} />
            项目仓库
          </a>
        )}
      </div>
    </div>
  );
};

export default Footer;
