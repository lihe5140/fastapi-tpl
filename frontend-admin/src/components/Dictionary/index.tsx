import {
  Checkbox,
  Radio,
  type RadioGroupProps,
  Select,
  type SelectProps,
  Tag,
} from 'antd';
import type { CheckboxGroupProps } from 'antd/es/checkbox';
import { useEffect, useState } from 'react';
import { adminRequest, backendError } from '@/services/backend';
import { menuIcons } from '../menuIcons';

export type DictValue = string | number;
export type DictOption = {
  value: DictValue;
  label: string;
  color: string;
  icon: string;
  is_default: boolean;
};
export function fetchDictionaries(codes: string[]) {
  return adminRequest<Record<string, DictOption[]>>(
    '/api/v1/admin/dictionaries/batch',
    { method: 'POST', data: { codes } },
  );
}
const pending = new Map<string, Promise<DictOption[]>>();
function requestOptions(code: string) {
  const previous = pending.get(code);
  if (previous) return previous;
  const task = adminRequest<DictOption[]>(
    `/api/v1/admin/dictionaries/${encodeURIComponent(code)}`,
    { method: 'GET' },
  ).finally(() => {
    if (pending.get(code) === task) pending.delete(code);
  });
  pending.set(code, task);
  return task;
}
export function refreshDictionary(code: string) {
  pending.delete(code);
  window.dispatchEvent(new CustomEvent('dictionary-change', { detail: code }));
}
export function useDict(code: string) {
  const [result, setResult] = useState<{
    code: string;
    options: DictOption[];
    error?: string;
  }>();
  useEffect(() => {
    let active = true;
    let version = 0;
    const load = () => {
      const current = ++version;
      setResult(undefined);
      requestOptions(code)
        .then((options) => {
          if (active && version === current) setResult({ code, options });
        })
        .catch((error) => {
          if (active && version === current)
            setResult({ code, options: [], error: backendError(error) });
        });
    };
    const refresh = (event: Event) => {
      if ((event as CustomEvent).detail === code) load();
    };
    window.addEventListener('dictionary-change', refresh);
    load();
    return () => {
      active = false;
      window.removeEventListener('dictionary-change', refresh);
    };
  }, [code]);
  const current = result?.code === code ? result : undefined;
  return {
    options: current?.options ?? [],
    loading: !current,
    error: current?.error,
  };
}

export function DictSelect({
  code,
  ...props
}: { code: string } & Omit<SelectProps, 'options'>) {
  const { options, loading, error } = useDict(code);
  return (
    <Select
      {...props}
      loading={loading}
      options={options}
      {...(error ? { status: 'error', notFoundContent: error } : {})}
    />
  );
}
export function DictRadio({
  code,
  ...props
}: { code: string } & Omit<RadioGroupProps, 'options'>) {
  const { options, loading, error } = useDict(code);
  return (
    error ??
    (loading ? '加载中…' : <Radio.Group {...props} options={options} />)
  );
}
export function DictCheckbox({
  code,
  ...props
}: { code: string } & Omit<CheckboxGroupProps<DictValue>, 'options'>) {
  const { options, loading, error } = useDict(code);
  return (
    error ??
    (loading ? '加载中…' : <Checkbox.Group {...props} options={options} />)
  );
}
export function OptionTag({ option }: { option: DictOption }) {
  return (
    <Tag
      color={option.color || undefined}
      icon={
        Object.hasOwn(menuIcons, option.icon)
          ? menuIcons[option.icon]
          : undefined
      }
    >
      {option.label}
    </Tag>
  );
}
export function DictTag({ code, value }: { code: string; value: DictValue }) {
  const { options, error } = useDict(code);
  const option = options.find((o) => o.value === value);
  return option ? (
    <OptionTag option={option} />
  ) : (
    <span title={error}>{value}</span>
  );
}
