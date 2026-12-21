import { SendOutlined } from '@ant-design/icons';
import { Alert, Button, Form, Input } from 'antd';
import { useState } from 'react';
import { adminRequest, backendError } from '@/services/backend';
import { endpoint } from '../types';

export default function TestMail({
  revision,
  disabled,
}: {
  revision: number;
  disabled: boolean;
}) {
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<{
    type: 'error' | 'success';
    text: string;
  }>();
  const send = async ({ recipient }: { recipient: string }) => {
    if (disabled || sending) return;
    setResult(undefined);
    setSending(true);
    try {
      const response = await adminRequest<{ message: string }>(
        `${endpoint}/mail/test`,
        { method: 'POST', data: { recipient, revision }, timeout: 90000 },
      );
      setResult({ type: 'success', text: response.message });
    } catch (e) {
      setResult({ type: 'error', text: backendError(e) });
    } finally {
      setSending(false);
    }
  };
  return (
    <Form<{ recipient: string }>
      colon={false}
      labelCol={{ sm: { flex: '144px' } }}
      wrapperCol={{ sm: { flex: 1 } }}
      onFinish={send}
      onValuesChange={() => setResult(undefined)}
    >
      <Form.Item
        label="测试收件人"
        name="recipient"
        rules={[
          { type: 'email', required: true, message: '请输入有效的收件邮箱' },
        ]}
        extra={
          disabled
            ? '请先保存配置或重新加载后再发送'
            : '仅使用已保存的配置，每分钟最多测试 3 次。收件地址不会保存。'
        }
      >
        <Input
          disabled={disabled || sending}
          maxLength={254}
          placeholder="请输入测试收件邮箱"
          autoComplete="off"
        />
      </Form.Item>
      <Form.Item label=" ">
        <Button
          icon={<SendOutlined />}
          htmlType="submit"
          loading={sending}
          disabled={disabled}
        >
          发送测试邮件
        </Button>
      </Form.Item>
      {result && !disabled && (
        <Alert showIcon type={result.type} title={result.text} />
      )}
    </Form>
  );
}
