import { Form, Input, InputNumber, message, Radio, Switch } from 'antd';
import AdminEditorDrawer from '@/components/AdminEditorDrawer';
import { type DictOption, refreshDictionary } from '@/components/Dictionary';
import IconPicker from '@/components/IconPicker';
import { adminRequest } from '@/services/backend';

type RecordBase = {
  id: number;
  remark: string;
  sort_order: number;
  status: 'active' | 'disabled';
  is_builtin: boolean;
};
export type Group = RecordBase & {
  name: string;
  code: string;
  value_type: 'integer' | 'string';
};
export type Item = RecordBase & DictOption;
export type Edit =
  { kind: 'type'; row?: Group } | { kind: 'item'; group: Group; row?: Item };
export const types = '/api/v1/admin/dict-types';
export const items = '/api/v1/admin/dict-items';
const required = [{ required: true, whitespace: true, message: '请输入内容' }];
export default function Editor({
  edit,
  close,
  saved,
}: {
  edit: Edit;
  close: () => void;
  saved: (id: number) => void;
}) {
  const row = edit.row;
  const title =
    (row ? '编辑' : '新增') + (edit.kind === 'type' ? '字典类型' : '字典项');
  return (
    <AdminEditorDrawer
      open
      compact
      title={title}
      width={520}
      onClose={close}
      initialValues={{
        sort_order: 0,
        status: 'active',
        remark: '',
        color: '',
        icon: '',
        is_default: false,
        value_type: 'string',
        ...row,
      }}
      onSave={async (fields) => {
        const data = { ...fields };
        if (edit.kind === 'item') {
          data.icon ??= '';
          data.color ??= '';
          if (row) delete data.value;
          else data.dict_type_id = edit.group.id;
        } else if (row) {
          delete data.code;
          delete data.value_type;
        }
        const base = edit.kind === 'type' ? types : items;
        const result = await adminRequest<Group | Item>(
          row ? `${base}/${row.id}` : base,
          { method: row ? 'PATCH' : 'POST', data },
        );
        refreshDictionary(
          edit.kind === 'type' ? (result as Group).code : edit.group.code,
        );
        saved(edit.kind === 'type' ? result.id : edit.group.id);
        message.success('保存成功');
      }}
    >
      {edit.kind === 'type' ? (
        <>
          <Form.Item name="name" label="字典名称" rules={required}>
            <Input maxLength={64} placeholder="例如：资产分类" />
          </Form.Item>
          <Form.Item
            name="code"
            label="字典编码"
            rules={[
              ...required,
              {
                pattern: /^[a-z][a-z0-9_]{0,63}$/,
                message: '以小写字母开头，仅支持小写字母、数字和下划线',
              },
            ]}
          >
            <Input
              maxLength={64}
              disabled={!!row}
              placeholder="例如：asset_category"
            />
          </Form.Item>
          <Form.Item
            name="value_type"
            label="值类型"
            extra="创建后编码和值类型不可修改"
          >
            <Radio.Group
              disabled={!!row}
              optionType="button"
              buttonStyle="solid"
              options={[
                { label: '字符串', value: 'string' },
                { label: '整数', value: 'integer' },
              ]}
            />
          </Form.Item>
        </>
      ) : (
        <>
          <Form.Item label="所属字典">{edit.group.name}</Form.Item>
          <Form.Item name="label" label="显示名称" rules={required}>
            <Input maxLength={64} />
          </Form.Item>
          <Form.Item
            name="value"
            label="键值"
            extra="创建后不可修改"
            rules={
              edit.group.value_type === 'integer'
                ? [{ required: true, type: 'integer', message: '请输入整数' }]
                : required
            }
          >
            {edit.group.value_type === 'integer' ? (
              <InputNumber
                disabled={!!row}
                min={Number.MIN_SAFE_INTEGER}
                max={Number.MAX_SAFE_INTEGER}
                precision={0}
              />
            ) : (
              <Input disabled={!!row} maxLength={128} />
            )}
          </Form.Item>
          <Form.Item name="icon" label="图标">
            <IconPicker />
          </Form.Item>
          <Form.Item
            name="color"
            label="标签颜色"
            rules={[
              {
                pattern: /^#[0-9a-fA-F]{6}$/,
                message: '请输入六位十六进制颜色',
              },
            ]}
          >
            <Input placeholder="#1677ff" maxLength={7} allowClear />
          </Form.Item>
          <Form.Item noStyle shouldUpdate>
            {({ getFieldValue }) =>
              getFieldValue('status') === 'active' && (
                <Form.Item
                  name="is_default"
                  label="默认项"
                  valuePropName="checked"
                  extra="启用后替换原默认项，停用时自动取消"
                >
                  <Switch />
                </Form.Item>
              )
            }
          </Form.Item>
        </>
      )}
      <Form.Item
        name="sort_order"
        label="排序"
        rules={[{ required: true, message: '请输入排序值' }]}
      >
        <InputNumber precision={0} min={0} max={999999} />
      </Form.Item>
      <Form.Item name="status" label="状态">
        <Radio.Group
          optionType="button"
          buttonStyle="solid"
          options={[
            { label: '已启用', value: 'active' },
            { label: '已禁用', value: 'disabled' },
          ]}
        />
      </Form.Item>
      <Form.Item name="remark" label="备注">
        <Input.TextArea rows={2} maxLength={255} />
      </Form.Item>
    </AdminEditorDrawer>
  );
}
