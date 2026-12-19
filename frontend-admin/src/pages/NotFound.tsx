import { history } from '@umijs/max';
import { Button, Result } from 'antd';
import React from 'react';

const NotFound: React.FC = () => (
  <Result
    status="404"
    title="页面不存在"
    extra={
      <Button type="primary" onClick={() => history.replace('/welcome')}>
        返回欢迎页
      </Button>
    }
  />
);

export default NotFound;
