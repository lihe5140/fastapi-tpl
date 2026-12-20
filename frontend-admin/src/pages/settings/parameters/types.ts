export const endpoint = '/api/v1/admin/settings';
export type Group = { code: string; label: string };
export type Field = {
  title: string;
  type: 'string' | 'integer' | 'boolean' | 'array';
  description?: string;
  widget?: 'textarea' | 'radio' | 'select' | 'password';
  configured?: boolean;
  enum?: string[];
  items?: { enum?: string[] };
  minimum?: number;
  maximum?: number;
  maxLength?: number;
  unit?: string;
};
export type Values = Record<string, string | number | boolean | string[]>;
export type Detail = Group & {
  revision: number;
  fields: Record<string, Field>;
  values: Values;
  locked: string[];
  overridden: string[];
};
export type Change = {
  revision: number;
  operator_name: string;
  created_at: string;
  operation: string;
  before_value: Values;
  after_value: Values;
};
