import { HomeOutlined } from '@ant-design/icons';
import { homePath } from '@root/config/routes/paths';
import { history } from '@umijs/max';
import { Button, Tooltip } from 'antd';
import React from 'react';
import { LangDropdown } from './LangDropdown';
import useHeaderActionStyles from './style';
import { VersionDropdown } from './VersionDropdown';

export const DocLink: React.FC = () => {
  const { styles } = useHeaderActionStyles();
  return (
    <Tooltip title="返回工作台">
      <Button
        type="text"
        className={styles.action}
        icon={<HomeOutlined />}
        aria-label="返回工作台"
        onClick={() => {
          history.push(homePath);
        }}
      />
    </Tooltip>
  );
};

export { LangDropdown, VersionDropdown };
