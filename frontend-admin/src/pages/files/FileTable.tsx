import { FileOutlined } from '@ant-design/icons';
import type { ActionType, ProColumns } from '@ant-design/pro-components';
import { Descriptions, Drawer, Image, message, Popconfirm, Tag } from 'antd';
import { useEffect, useRef, useState } from 'react';
import AdminTable, { type AdminRecord } from '@/components/AdminTable';
import FileUpload, { endpoint, formatSize } from '@/components/FileUpload';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';
import { usePermissions } from '../system/usePermissions';

const categories: Record<string, string> = {
  image: '图片',
  document: '文档',
  avatar: '头像',
};
const path = (row: AdminRecord) => `${endpoint}/${row.file_code}`;
function Thumbnail({ url }: { url: string }) {
  const [src, setSrc] = useState<string>();
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    let link = '';
    adminRequest<Blob>(url, { method: 'GET', responseType: 'blob' })
      .then((blob) => {
        if (active) {
          link = URL.createObjectURL(blob);
          setSrc(link);
        }
      })
      .catch((e) => {
        if (active) setError(backendError(e));
      });
    return () => {
      active = false;
      if (link) URL.revokeObjectURL(link);
    };
  }, [url]);
  return src ? (
    <Image
      width={36}
      height={36}
      style={{ objectFit: 'cover', borderRadius: 4 }}
      src={src}
    />
  ) : (
    <FileOutlined title={error || '加载中'} />
  );
}
export default function FileTable({ recycle = false }: { recycle?: boolean }) {
  const { can } = usePermissions();
  const action = useRef<ActionType | undefined>(undefined);
  const [meta, setMeta] = useState<{
    retention_days?: number;
    uploader?: string;
  }>({});
  const [detail, setDetail] = useState<AdminRecord>();
  const show = async (row: AdminRecord) => {
    try {
      const [info, refs] = await Promise.all([
        getAdminModuleData<AdminRecord>(`${path(row)}/detail`),
        getAdminModuleData<string[]>(`${path(row)}/references`),
      ]);
      setDetail({ ...info, refs: refs.join('、') || '暂无引用' });
    } catch (e) {
      message.error(backendError(e));
    }
  };
  const download = async (row: AdminRecord) => {
    try {
      const data = await adminRequest<Blob>(`${path(row)}/download`, {
        method: 'GET',
        responseType: 'blob',
      });
      const a = document.createElement('a');
      a.download = String(row.original_name);
      a.href = URL.createObjectURL(data);
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    } catch (e) {
      message.error(backendError(e));
    }
  };
  const change = async (row: AdminRecord) => {
    try {
      await adminRequest(path(row) + (recycle ? '/restore' : ''), {
        method: recycle ? 'POST' : 'DELETE',
      });
      message.success(recycle ? '文件已恢复' : '已移入回收站');
      action.current?.reload();
    } catch (e) {
      message.error(backendError(e));
    }
  };
  const columns: ProColumns<AdminRecord>[] = [
    { title: '文件名', dataIndex: 'name', hideInTable: true },
    {
      title: '上传时间',
      dataIndex: 'range',
      valueType: 'dateRange',
      hideInTable: true,
      search: {
        transform: ([start, end]) => ({
          start: `${start}T00:00:00`,
          end: `${end}T23:59:59.999999`,
        }),
      },
    },
    {
      title: '文件名',
      dataIndex: 'original_name',
      width: 260,
      ellipsis: true,
      search: false,
      render: (_, row) => (
        <span title={String(row.original_name)}>
          {!recycle && can('files.preview') && row.category !== 'document' ? (
            <Thumbnail url={`${path(row)}/preview`} />
          ) : (
            <FileOutlined />
          )}{' '}
          {String(row.original_name)}
        </span>
      ),
    },
    {
      title: '分类',
      dataIndex: 'category',
      valueType: 'select',
      valueEnum: categories,
      render: (_, row) => <Tag>{categories[String(row.category)]}</Tag>,
    },
    {
      title: '格式',
      dataIndex: 'extension',
      search: false,
      renderText: (t) => String(t).toUpperCase(),
    },
    {
      title: '大小',
      dataIndex: 'size',
      search: false,
      renderText: (t) => formatSize(Number(t)),
    },
    { title: '存储实例', dataIndex: 'storage_name' },
    { title: '上传人', search: false, render: () => meta.uploader },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      valueType: 'dateTime',
      search: false,
    },
    ...(recycle
      ? [
          {
            title: '删除时间',
            dataIndex: 'deleted_at',
            valueType: 'dateTime' as const,
            search: false as const,
          },
        ]
      : []),
    {
      title: '操作',
      valueType: 'option',
      fixed: 'right',
      render: (_, row) => [
        !recycle && can('files.detail') && (
          <a key="detail" onClick={() => show(row)}>
            详情
          </a>
        ),
        !recycle && can('files.download') && (
          <a key="download" onClick={() => download(row)}>
            下载
          </a>
        ),
        can(recycle ? 'files.restore' : 'files.delete') && (
          <Popconfirm
            key="change"
            title={recycle ? '恢复此文件？' : '将此文件移入回收站？'}
            onConfirm={() => change(row)}
          >
            <a>{recycle ? '恢复' : '删除'}</a>
          </Popconfirm>
        ),
      ],
    },
  ];
  return (
    <AdminTable
      endpoint={endpoint + (recycle ? '/recycle' : '')}
      headerTitle={
        recycle
          ? `回收站${meta.retention_days ? `（保留 ${meta.retention_days} 天）` : ''}`
          : '文件列表'
      }
      actionRef={action}
      paginated
      rowKey="file_code"
      columns={columns}
      filters={['name', 'category', 'storage_name', 'start', 'end']}
      onRecordsLoaded={(_, page) => {
        if (page) setMeta(page as typeof meta);
      }}
      toolBarRender={() =>
        !recycle && can('files.upload')
          ? [
              <FileUpload
                key="upload"
                onComplete={() => action.current?.reloadAndRest?.()}
              />,
            ]
          : []
      }
    >
      <Drawer
        title="文件详情"
        open={!!detail}
        onClose={() => setDetail(undefined)}
        size="min(480px,100vw)"
      >
        {detail && (
          <Descriptions
            column={1}
            items={Object.entries({
              original_name: '名称',
              file_code: '文件标识',
              mime_type: '格式',
              size: '大小',
              storage_name: '存储实例',
              storage_type: '存储驱动',
              created_at: '上传时间',
              refs: '业务关联',
              sha256: 'SHA-256',
            }).map(([key, label]) => ({
              key,
              label,
              children: (
                <span style={{ overflowWrap: 'anywhere' }}>
                  {key === 'size'
                    ? formatSize(Number(detail.size))
                    : key === 'created_at'
                      ? String(detail[key]).replace('T', ' ')
                      : String(detail[key])}
                </span>
              ),
            }))}
          />
        )}
      </Drawer>
    </AdminTable>
  );
}
