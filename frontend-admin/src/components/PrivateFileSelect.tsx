import { useQuery } from '@tanstack/react-query';
import { Select, Space } from 'antd';
import { useState } from 'react';
import { usePermissions } from '@/hooks/usePermissions';
import { backendError, getAdminModuleData } from '@/services/backend';
import FileUpload, { endpoint } from './FileUpload';

type FileItem = { file_code: string; original_name: string };
type Props = {
  value?: string;
  onChange?: (code?: string) => void;
  initialFile?: FileItem;
};

export default function PrivateFileSelect({
  value,
  onChange,
  initialFile,
}: Props) {
  const { can, accountId } = usePermissions();
  const [keyword, setKeyword] = useState('');
  const files = useQuery({
    queryKey: ['private-files', accountId, keyword],
    queryFn: () =>
      getAdminModuleData<{ items: FileItem[] }>(endpoint, {
        name: keyword,
        page: 1,
        page_size: 50,
      }),
    enabled: can('files.list'),
    gcTime: 0,
    retry: false,
  });
  const items = files.data?.items ?? [];
  const options =
    initialFile && !items.some((f) => f.file_code === initialFile.file_code)
      ? [initialFile, ...items]
      : items;
  return (
    <Space.Compact block>
      <Select
        allowClear
        style={{ flex: 1, minWidth: 0 }}
        value={value}
        onChange={onChange}
        placeholder="搜索本人已上传的文件"
        loading={files.isFetching}
        showSearch={{ filterOption: false, onSearch: setKeyword }}
        options={options.map((f) => ({
          label: f.original_name,
          value: f.file_code,
        }))}
        notFoundContent={
          files.isError ? backendError(files.error) : '没有匹配的文件'
        }
      />
      {can('files.upload') && can('files.limits') && (
        <FileUpload
          onComplete={() => {
            setKeyword('');
            void files.refetch();
          }}
        />
      )}
    </Space.Compact>
  );
}
