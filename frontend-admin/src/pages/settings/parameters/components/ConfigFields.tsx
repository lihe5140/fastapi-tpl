import { brand } from '@root/config/brand';
import { Form, Input, InputNumber, Radio, Select, Switch, Tag } from 'antd';
import type { Detail, Field } from '../types';

function control(name: string, field: Field, disabled: boolean) {
  if (field.widget === 'password')
    return (
      <Input.Password
        disabled={disabled}
        maxLength={512}
        autoComplete="new-password"
        placeholder={
          field.configured ? '已配置，留空不修改' : '请输入 SMTP 授权密码'
        }
      />
    );
  if (field.type === 'boolean') return <Switch disabled={disabled} />;
  if (field.type === 'integer')
    return (
      <InputNumber
        disabled={disabled}
        min={field.minimum}
        max={field.maximum}
        precision={0}
        suffix={field.unit}
        style={{ width: 210 }}
      />
    );
  const choices = field.enum ?? field.items?.enum;
  if (choices) {
    const options = choices.map((value) => ({ value, label: value }));
    if (field.widget === 'radio')
      return <Radio.Group disabled={disabled} options={options} />;
    return (
      <Select
        disabled={disabled}
        options={options}
        mode={field.type === 'array' ? 'multiple' : undefined}
      />
    );
  }
  if (field.widget === 'textarea')
    return (
      <Input.TextArea
        disabled={disabled}
        rows={2}
        maxLength={field.maxLength}
      />
    );
  return (
    <Input
      disabled={disabled}
      allowClear
      maxLength={field.maxLength}
      placeholder={name === 'system_name' ? brand.name : undefined}
    />
  );
}

export default function ConfigFields({
  group,
  readOnly,
}: {
  group: Detail;
  readOnly: boolean;
}) {
  const enabled = Form.useWatch('enabled') ?? group.values.enabled;
  const mail = group.code === 'mail';
  const fields = Object.entries(group.fields);
  if (mail) {
    const password = fields.findIndex(([name]) => name === 'smtp_password');
    if (password >= 0)
      fields.splice(
        fields.findIndex(([name]) => name === 'username') + 1,
        0,
        ...fields.splice(password, 1),
      );
  }
  return fields.map(([name, field]) => {
    if (mail && !enabled && name !== 'enabled') return null;
    const required =
      mail &&
      (['smtp_host', 'username', 'sender_email'].includes(name) ||
        (field.widget === 'password' && !field.configured));
    const locked = group.locked.includes(name);
    return (
      <Form.Item
        key={name}
        name={name}
        label={field.title}
        extra={
          <>
            {locked && <Tag>部署锁定</Tag>}
            {field.description}
          </>
        }
        valuePropName={field.type === 'boolean' ? 'checked' : 'value'}
        rules={
          field.type === 'integer'
            ? [
                {
                  required: true,
                  type: 'integer',
                  min: field.minimum,
                  max: field.maximum,
                  message: `请输入 ${field.minimum} 至 ${field.maximum} 之间的整数`,
                },
              ]
            : mail && ['sender_email', 'reply_to'].includes(name)
              ? [{ required, type: 'email', message: '请填写有效的邮箱地址' }]
              : required
                ? [
                    {
                      required: true,
                      whitespace: true,
                      message: `请填写${field.title}`,
                    },
                  ]
                : []
        }
      >
        {control(name, field, readOnly || locked)}
      </Form.Item>
    );
  });
}
