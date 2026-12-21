import { homePath } from '@root/config/routes/paths';
import { Button, Card, Result } from 'antd';

const descriptions = {
  '403': '当前账号没有访问此页面的权限。如需访问，请联系管理员。',
  '404': '你访问的页面不存在，或地址已变更。',
  '500': '页面暂时无法加载，请稍后重试。',
};

type ExceptionResultProps = {
  status: keyof typeof descriptions;
  onRetry?: () => void;
};

export default function ExceptionResult({
  status,
  onRetry,
}: ExceptionResultProps) {
  return (
    <Card variant="borderless">
      <Result
        status={status}
        title={status}
        subTitle={descriptions[status]}
        extra={[
          onRetry && (
            <Button key="retry" type="primary" onClick={onRetry}>
              重试
            </Button>
          ),
          <Button
            key="home"
            type={onRetry ? 'default' : 'primary'}
            href={homePath}
          >
            返回工作台
          </Button>,
        ].filter(Boolean)}
      />
    </Card>
  );
}
