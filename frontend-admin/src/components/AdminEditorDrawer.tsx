import { Button, Drawer, Form, message, Space } from 'antd';
import { type ReactNode, useId, useState } from 'react';
import { backendError } from '@/services/backend';

type AdminEditorDrawerProps = {
  open: boolean;
  title: string;
  width?: number;
  formKey?: string;
  initialValues?: Record<string, unknown>;
  onClose: () => void;
  onSave: (values: Record<string, unknown>) => Promise<void>;
  children: ReactNode;
};

export default function AdminEditorDrawer({
  open,
  title,
  width = 560,
  formKey,
  initialValues,
  onClose,
  onSave,
  children,
}: AdminEditorDrawerProps) {
  const formId = useId();
  const [saving, setSaving] = useState(false);

  return (
    <Drawer
      open={open}
      title={title}
      size={`min(${width}px, 100vw)`}
      destroyOnHidden
      styles={{ footer: { textAlign: 'end' } }}
      onClose={saving ? undefined : onClose}
      footer={
        <Space>
          <Button disabled={saving} onClick={onClose}>
            取消
          </Button>
          <Button
            type="primary"
            htmlType="submit"
            form={formId}
            loading={saving}
          >
            保存
          </Button>
        </Space>
      }
    >
      <Form
        key={formKey}
        id={formId}
        layout="vertical"
        initialValues={initialValues}
        onFinish={async (values: Record<string, unknown>) => {
          if (saving) return;
          setSaving(true);
          try {
            await onSave(values);
            onClose();
          } catch (error) {
            message.error(backendError(error));
          } finally {
            setSaving(false);
          }
        }}
      >
        {children}
      </Form>
    </Drawer>
  );
}
