import './AdminEditorDrawer.css';
import { Alert, Button, Drawer, Form, message, Space } from 'antd';
import { type ReactNode, useId, useState } from 'react';
import { backendError } from '@/services/backend';
import { FormSkeleton } from './Skeleton';

type AdminEditorDrawerProps = {
  open: boolean;
  loading?: boolean;
  error?: string;
  onRetry?: () => void;
  loadingContent?: ReactNode;
  title: string;
  width?: number;
  compact?: boolean;
  confirmText?: string;
  formKey?: string;
  initialValues?: Record<string, unknown>;
  onClose: () => void;
  onSave: (values: Record<string, unknown>) => Promise<void>;
  children: ReactNode;
};

export default function AdminEditorDrawer({
  open,
  loading,
  error,
  onRetry,
  loadingContent,
  title,
  width = 560,
  compact = false,
  confirmText = '保存',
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
      closable={compact ? { placement: 'end', disabled: saving } : true}
      styles={{
        footer: { textAlign: 'end', ...(compact && { padding: '8px 12px' }) },
        ...(compact && {
          header: { padding: '16px' },
          body: { padding: '14px 12px' },
        }),
      }}
      onClose={saving ? undefined : onClose}
      footer={
        <Space>
          <Button
            {...(compact && {
              color: 'default' as const,
              variant: 'outlined' as const,
            })}
            disabled={saving}
            onClick={onClose}
          >
            取消
          </Button>
          <Button
            type="primary"
            htmlType="submit"
            form={formId}
            loading={saving}
            disabled={loading || !!error}
          >
            {confirmText}
          </Button>
        </Space>
      }
    >
      {error ? (
        <Alert
          type="error"
          title={error}
          action={onRetry && <Button onClick={onRetry}>重试</Button>}
        />
      ) : loading ? (
        (loadingContent ?? <FormSkeleton />)
      ) : (
        <Form
          key={formKey}
          id={formId}
          layout={compact ? 'horizontal' : 'vertical'}
          colon={compact ? false : undefined}
          variant={compact ? 'outlined' : undefined}
          wrapperCol={compact ? { flex: 1 } : undefined}
          className={compact ? 'compact-editor-form' : undefined}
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
      )}
    </Drawer>
  );
}
