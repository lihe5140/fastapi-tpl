import { AppstoreOutlined } from '@ant-design/icons';
import { Button, Input, Popover, Segmented, theme } from 'antd';
import { useState } from 'react';
import { iconOptions, menuIcons } from '../menuIcons';
import './index.css';

const categories = ['全部', ...new Set(iconOptions.map((o) => o.group))];

export default function IconPicker({
  value,
  onChange,
  id,
}: {
  value?: string | null;
  onChange?: (value: string | null) => void;
  id?: string;
}) {
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState('全部');
  const [search, setSearch] = useState('');
  const { token } = theme.useToken();
  const keyword = search
    .trim()
    .toLowerCase()
    .replace(/outlined$/, '');
  const matches = iconOptions.filter(
    (o) =>
      (category === '全部' || o.group === category) &&
      (o.label.includes(keyword) || o.value.toLowerCase().includes(keyword)),
  );
  const choose = (code: string | null) => {
    onChange?.(code);
    setOpen(false);
  };
  return (
    <Popover
      placement="bottomRight"
      trigger="click"
      open={open}
      onOpenChange={(visible) => {
        setOpen(visible);
        if (visible) {
          setSearch('');
          setCategory('全部');
        }
      }}
      content={
        <div className="icon-picker-panel">
          <Input
            allowClear
            placeholder="搜索图标名称或中文关键词"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Segmented
            block
            size="small"
            options={categories}
            value={category}
            onChange={setCategory}
          />
          <div className="icon-picker-grid">
            {matches.map((o) => (
              <Button
                key={o.value}
                type={value === o.value ? 'primary' : 'text'}
                title={`${o.label} · ${o.value}`}
                aria-label={o.value}
                aria-pressed={value === o.value}
                icon={o.icon}
                onClick={() => choose(o.value)}
              />
            ))}
            {!matches.length && <span>没有匹配的图标</span>}
          </div>
          <Button
            type="link"
            size="small"
            disabled={!value}
            onClick={() => choose(null)}
          >
            清除图标
          </Button>
        </div>
      }
    >
      <Button
        id={id}
        block
        className="icon-picker-trigger"
        style={{
          borderColor: token.colorBorder,
          background: token.colorBgContainer,
        }}
      >
        {value && Object.hasOwn(menuIcons, value) && menuIcons[value]}
        <span
          style={{
            flex: 1,
            textAlign: 'left',
            color: value ? token.colorText : token.colorTextPlaceholder,
          }}
        >
          {value || '请选择'}
        </span>
        <AppstoreOutlined />
      </Button>
    </Popover>
  );
}
