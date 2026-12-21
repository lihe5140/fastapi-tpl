import { PlusOutlined, SearchOutlined } from '@ant-design/icons';
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  message,
  Popconfirm,
  Space,
  Table,
  Tag,
} from 'antd';
import { useEffect, useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import { OptionTag, refreshDictionary } from '@/components/Dictionary';
import { TableSkeleton, TreeSkeleton } from '@/components/Skeleton';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import Editor, {
  type Edit,
  type Group,
  type Item,
  items,
  types,
} from './components/Editor';
import './index.css';

function useList<T>(path: string, revision: number) {
  const [state, setState] = useState<{
    path: string;
    revision: number;
    rows: T[];
    error?: string;
  }>();
  useEffect(() => {
    let active = true;
    if (path)
      getAdminModuleData<T[]>(path)
        .then((rows) => {
          if (active) setState({ path, revision, rows });
        })
        .catch((e) => {
          if (active)
            setState({ path, revision, rows: [], error: backendError(e) });
        });
    return () => {
      active = false;
    };
  }, [path, revision]);
  return state?.path === path && state.revision === revision
    ? state
    : undefined;
}

export default function Dictionaries() {
  const { can } = usePermissions();
  const [revision, setRevision] = useState(0);
  const [edit, setEdit] = useState<Edit>();
  const [selected, setSelected] = useState<number>();
  const [query, setQuery] = useState('');
  const groups = useList<Group>(types, revision);
  const filtered = groups?.rows.filter((g) =>
    `${g.name} ${g.code}`.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const group = filtered?.find((g) => g.id === selected) ?? filtered?.[0];
  const entries = useList<Item>(
    group ? `${types}/${group.id}/items` : '',
    revision,
  );
  const reload = () => setRevision((n) => n + 1);
  const remove = async (path: string, id: number) => {
    if (!group) return;
    try {
      await adminRequest(`${path}/${id}`, { method: 'DELETE' });
      refreshDictionary(group.code);
      message.success('删除成功');
      reload();
    } catch (e) {
      message.error(backendError(e));
    }
  };
  const failure = groups?.error || entries?.error;
  return (
    <AdminPageContainer title={false} className="dict-page">
      <div className="dict-layout">
        <Card
          title="字典类型"
          extra={
            can('dict.type.create') && (
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setEdit({ kind: 'type' })}
              >
                新增
              </Button>
            )
          }
        >
          <Input
            allowClear
            prefix={<SearchOutlined />}
            placeholder="搜索字典名称或编码"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <div className="dict-list">
            {!filtered ? (
              <TreeSkeleton />
            ) : filtered.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description={query ? '没有匹配的字典' : '暂无字典类型'}
              />
            ) : (
              filtered.map((g) => (
                <button
                  type="button"
                  key={g.id}
                  aria-pressed={g.id === group?.id}
                  onClick={() => setSelected(g.id)}
                >
                  <span>
                    {g.name}
                    {g.is_builtin && <Tag>内置</Tag>}
                    {g.status === 'disabled' && <Tag>已禁用</Tag>}
                  </span>
                  <small>{g.code}</small>
                </button>
              ))
            )}
          </div>
        </Card>
        <Card>
          {failure ? (
            <Alert
              type="error"
              title={failure}
              action={<Button onClick={reload}>重试</Button>}
            />
          ) : !groups || (group && !entries) ? (
            <TableSkeleton />
          ) : !group ? (
            <Empty
              description={query ? '请调整搜索条件' : '请先新增字典类型'}
            />
          ) : (
            <>
              <div className="dict-heading">
                <div>
                  <strong>{group.name}</strong>{' '}
                  <Tag>
                    {group.value_type === 'integer' ? '整数' : '字符串'}
                  </Tag>
                  {group.status === 'disabled' && <Tag>已禁用</Tag>}
                  <small>{group.code}</small>
                </div>
                <Space wrap>
                  {can('dict.type.update') && (
                    <Button
                      onClick={() => setEdit({ kind: 'type', row: group })}
                    >
                      编辑类型
                    </Button>
                  )}
                  {can('dict.type.delete') && !group.is_builtin && (
                    <Popconfirm
                      title="确定删除该字典类型？"
                      onConfirm={() => remove(types, group.id)}
                    >
                      <Button danger>删除类型</Button>
                    </Popconfirm>
                  )}
                  {can('dict.item.create') && (
                    <Button
                      type="primary"
                      icon={<PlusOutlined />}
                      onClick={() => setEdit({ kind: 'item', group })}
                    >
                      新增字典项
                    </Button>
                  )}
                </Space>
              </div>
              {group.remark && <p>{group.remark}</p>}
              <Table<Item>
                rowKey="id"
                key={group.id}
                dataSource={entries?.rows}
                size="middle"
                scroll={{ x: 690 }}
                pagination={{ hideOnSinglePage: true, defaultPageSize: 15 }}
                columns={[
                  {
                    title: '标签',
                    render: (_, item) => (
                      <>
                        <OptionTag option={item} />
                        {item.is_default && <Tag color="blue">默认</Tag>}
                        {item.is_builtin && <Tag>内置</Tag>}
                      </>
                    ),
                  },
                  { title: '键值', dataIndex: 'value', ellipsis: true },
                  { title: '排序', dataIndex: 'sort_order', width: 76 },
                  {
                    title: '状态',
                    dataIndex: 'status',
                    width: 92,
                    render: (value) =>
                      value === 'active' ? (
                        <Tag color="success">已启用</Tag>
                      ) : (
                        <Tag>已禁用</Tag>
                      ),
                  },
                  {
                    title: '备注',
                    dataIndex: 'remark',
                    ellipsis: true,
                    render: (value) => value || '—',
                  },
                  {
                    title: '操作',
                    width: 122,
                    hidden:
                      !can('dict.item.update') && !can('dict.item.delete'),
                    render: (_, row) => (
                      <Space>
                        {can('dict.item.update') && (
                          <Button
                            size="small"
                            type="link"
                            onClick={() =>
                              setEdit({ kind: 'item', group, row })
                            }
                          >
                            编辑
                          </Button>
                        )}
                        {can('dict.item.delete') && !row.is_builtin && (
                          <Popconfirm
                            title="确定删除该字典项？"
                            description="已被业务引用的键值建议停用。"
                            onConfirm={() => remove(items, row.id)}
                          >
                            <Button size="small" type="link" danger>
                              删除
                            </Button>
                          </Popconfirm>
                        )}
                      </Space>
                    ),
                  },
                ]}
              />
            </>
          )}
        </Card>
      </div>
      {edit && (
        <Editor
          edit={edit}
          close={() => setEdit(undefined)}
          saved={(id) => {
            setQuery('');
            setSelected(id);
            reload();
          }}
        />
      )}
    </AdminPageContainer>
  );
}
