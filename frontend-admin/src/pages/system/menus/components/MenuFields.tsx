import {
  Checkbox,
  Form,
  Input,
  InputNumber,
  Radio,
  Select,
  TreeSelect,
} from 'antd';
import { useRef } from 'react';
import type { AdminRecord } from '@/components/AdminTable';
import IconPicker from '@/components/IconPicker';
import {
  catalogPaths,
  pagePaths,
  parentOptions,
  suggestCode,
} from '../options';
import '../menus.css';

const types = [
  { value: 'catalog', label: '目录' },
  { value: 'menu', label: '菜单' },
  { value: 'link', label: '外链' },
];

export default function MenuFields({
  record,
  records,
  codes,
}: {
  record?: AdminRecord;
  records: AdminRecord[];
  codes: Set<string>;
}) {
  const form = Form.useFormInstance();
  const type = Form.useWatch('menu_type', form) ?? record?.menu_type ?? 'menu';
  const link = type === 'link';
  const catalog = type === 'catalog';
  const manual = useRef(!!record);
  const suffix = useRef(Date.now().toString(36));
  const recommend = (kind: string, path?: string) => {
    if (manual.current) return;
    form.setFieldValue(
      'code',
      suggestCode(path, `${kind}_${suffix.current}`, codes),
    );
  };
  const paths = catalog ? catalogPaths : pagePaths;
  const options = paths.map((path) => ({ value: path, label: path }));
  if (
    record?.path &&
    record.menu_type === type &&
    !paths.includes(record.path)
  ) {
    options.unshift({ value: record.path, label: record.path });
  }
  return (
    <div className="menu-fields">
      <Form.Item className="menu-wide" label="类型" name="menu_type">
        <Radio.Group
          buttonStyle="solid"
          optionType="button"
          options={types.map((t) => ({
            ...t,
            disabled: t.value === 'link' && !!record?.children?.length,
          }))}
          disabled={record?.bound === true}
          onChange={(e) => {
            form.setFieldValue('path', undefined);
            recommend(e.target.value);
          }}
        />
      </Form.Item>
      <Form.Item
        label="菜单名称"
        name="name"
        rules={[
          { required: true, whitespace: true, message: '请输入菜单名称。' },
          {
            pattern: /[\u4e00-\u9fff]/,
            message: '菜单名称至少包含一个中文字符。',
          },
        ]}
      >
        <Input placeholder="请输入" maxLength={64} />
      </Form.Item>
      <Form.Item label="上级菜单" name="parent_id">
        <TreeSelect
          placeholder="顶级菜单"
          allowClear
          showSearch={{ treeNodeFilterProp: 'title' }}
          treeDefaultExpandAll
          treeData={parentOptions(records, record?.id)}
        />
      </Form.Item>
      <Form.Item
        label="菜单编码"
        name="code"
        rules={[
          { required: true, message: '请输入或选择路由生成编码。' },
          {
            pattern: /^[A-Za-z][A-Za-z0-9_.:-]*$/,
            message: '以字母开头，可用数字、点、下划线、冒号和连字符。',
          },
          {
            validator: (_, v) =>
              v !== record?.code && codes.has(v)
                ? Promise.reject(new Error('菜单编码已存在。'))
                : Promise.resolve(),
          },
        ]}
      >
        <Input
          placeholder="选择路由后自动推荐"
          maxLength={64}
          disabled={record?.bound === true}
          onChange={(e) => {
            manual.current = !!e.target.value;
          }}
        />
      </Form.Item>
      {link ? (
        <Form.Item
          label="链接地址"
          name="external_url"
          rules={[
            { required: true, message: '请输入链接地址。' },
            {
              validator: (_, v) => {
                if (!v) return Promise.resolve();
                try {
                  if (/^https?:\/\//i.test(v) && new URL(v).hostname)
                    return Promise.resolve();
                } catch {}
                return Promise.reject(
                  new Error('请输入完整的 HTTP 或 HTTPS 地址。'),
                );
              },
            },
          ]}
        >
          <Input maxLength={512} placeholder="https://example.com" />
        </Form.Item>
      ) : (
        <Form.Item
          label="路由地址"
          name="path"
          rules={[{ required: !catalog, message: '请选择已注册的页面路由。' }]}
        >
          <Select
            showSearch
            allowClear={catalog}
            placeholder={catalog ? '可选，留空作为分组' : '请选择'}
            options={options}
            onChange={(path) => recommend(type, path)}
          />
        </Form.Item>
      )}
      <Form.Item label="图标" name="icon">
        <IconPicker />
      </Form.Item>
      {link && (
        <Form.Item label="打开方式" name="target">
          <Radio.Group
            buttonStyle="solid"
            optionType="button"
            options={[
              { value: '_blank', label: '新窗口' },
              { value: '_self', label: '当前窗口' },
            ]}
          />
        </Form.Item>
      )}
      <Form.Item
        label="排序值"
        name="sort_order"
        rules={[
          {
            required: true,
            type: 'integer',
            min: 0,
            message: '请输入非负整数。',
          },
        ]}
      >
        <InputNumber min={0} precision={0} style={{ width: '100%' }} />
      </Form.Item>
      <Form.Item label="状态" name="status">
        <Radio.Group
          buttonStyle="solid"
          optionType="button"
          options={[
            { value: 'active', label: '已启用' },
            { value: 'disabled', label: '已禁用' },
          ]}
        />
      </Form.Item>
      <Form.Item label="显示设置" className="menu-wide">
        <div className="menu-flags">
          <Form.Item noStyle name="hidden" valuePropName="checked">
            <Checkbox>隐藏菜单</Checkbox>
          </Form.Item>
          {!link && (
            <>
              <Form.Item
                noStyle
                name="hide_in_breadcrumb"
                valuePropName="checked"
              >
                <Checkbox>隐藏面包屑</Checkbox>
              </Form.Item>
              <Form.Item
                noStyle
                name="hide_children_in_menu"
                valuePropName="checked"
              >
                <Checkbox>隐藏子菜单</Checkbox>
              </Form.Item>
              <Form.Item noStyle name="flat_menu" valuePropName="checked">
                <Checkbox>子菜单提升到上级</Checkbox>
              </Form.Item>
            </>
          )}
        </div>
      </Form.Item>
    </div>
  );
}
