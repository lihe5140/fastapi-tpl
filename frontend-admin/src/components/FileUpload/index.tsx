import { UploadOutlined } from '@ant-design/icons';
import { Alert, Button, Drawer, message, Progress, Space, Upload } from 'antd';
import { useEffect, useRef, useState } from 'react';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
} from '@/services/backend';

export const endpoint = '/api/v1/admin/files';
type Limits = {
  enabled: boolean;
  formats: string[];
  file_max_size_mb: number;
  image_max_size_mb: number;
  batch_limit: number;
};
type Job = {
  id: number;
  file: File;
  percent: number;
  status: '等待中' | '上传中' | '成功' | '已取消' | '失败';
  error?: string;
  controller: AbortController;
};
export const formatSize = (bytes: number) =>
  bytes < 1024
    ? `${bytes} B`
    : bytes < 1048576
      ? `${(bytes / 1024).toFixed(1)} KB`
      : `${(bytes / 1048576).toFixed(2)} MB`;

export default function FileUpload({ onComplete }: { onComplete: () => void }) {
  const [open, setOpen] = useState(false);
  const [limits, setLimits] = useState<Limits>();
  const [error, setError] = useState('');
  const [jobs, setJobs] = useState<Job[]>([]);
  const sequence = useRef(0);
  const active = useRef(new Set<AbortController>());
  const busy = jobs.some((j) => j.status === '等待中' || j.status === '上传中');
  useEffect(() => {
    const tasks = active.current;
    return () => {
      for (const controller of tasks) controller.abort();
    };
  }, []);
  useEffect(() => {
    if (!open) return;
    let mounted = true;
    setError('');
    setLimits(undefined);
    getAdminModuleData<Limits>(`${endpoint}/limits`)
      .then((data) => {
        if (mounted) setLimits(data);
      })
      .catch((e) => {
        if (mounted) setError(backendError(e));
      });
    return () => {
      mounted = false;
    };
  }, [open]);
  const run = async (files: File[], retry?: number) => {
    if (!limits || busy) return;
    if (files.length > limits.batch_limit) {
      message.warning(`每次最多选择 ${limits.batch_limit} 个文件`);
      return;
    }
    const list = retry === undefined ? [] : [...jobs];
    const queue = files.map((file, i) => {
      const job: Job = {
        id: ++sequence.current,
        file,
        percent: 0,
        status: '等待中',
        controller: new AbortController(),
      };
      active.current.add(job.controller);
      list[retry ?? i] = job;
      return job;
    });
    const draw = () => setJobs([...list]);
    draw();
    let saved = false;
    const worker = async () => {
      for (let job = queue.shift(); job; job = queue.shift()) {
        const item = job;
        const controller = item.controller;
        try {
          if (controller.signal.aborted) {
            item.status = '已取消';
            continue;
          }
          const ext =
            item.file.name
              .split('.')
              .pop()
              ?.toLowerCase()
              .replace(/^jpeg$/, 'jpg') || '';
          const max = ['png', 'jpg', 'webp'].includes(ext)
            ? Math.min(limits.file_max_size_mb, limits.image_max_size_mb)
            : limits.file_max_size_mb;
          if (
            !limits.formats.includes(ext) ||
            item.file.size > max * 1048576 ||
            !item.file.size
          ) {
            item.error = !item.file.size
              ? '文件为空'
              : !limits.formats.includes(ext)
                ? '不支持此格式'
                : `超过 ${max} MB 限制`;
            item.status = '失败';
            continue;
          }
          const data = new FormData();
          data.append('file', item.file);
          item.status = '上传中';
          draw();
          await adminRequest(`${endpoint}/upload`, {
            method: 'POST',
            data,
            signal: controller.signal,
            timeout: 120000,
            onUploadProgress: ({ loaded }: { loaded: number }) => {
              if (item.status === '上传中') {
                item.percent = Math.min(
                  99,
                  Math.round((loaded / item.file.size) * 100),
                );
                draw();
              }
            },
          });
          item.percent = 100;
          item.status = '成功';
          saved = true;
        } catch (e) {
          item.status = controller.signal.aborted ? '已取消' : '失败';
          if (!controller.signal.aborted) item.error = backendError(e);
        } finally {
          active.current.delete(controller);
          draw();
        }
      }
    };
    await Promise.all(
      Array.from({ length: Math.min(files.length, 3) }, worker),
    );
    if (saved) onComplete();
  };
  return (
    <>
      <Button
        type="primary"
        icon={<UploadOutlined />}
        onClick={() => setOpen(true)}
      >
        上传文件
      </Button>
      <Drawer
        open={open}
        title="上传文件"
        size="min(520px,100vw)"
        onClose={() => {
          setOpen(false);
          if (!busy) setJobs([]);
        }}
        extra={busy ? '后台上传中' : null}
      >
        {error && <Alert type="error" title={error} />}
        {limits && !limits.enabled && (
          <Alert type="warning" title="已关闭文件上传" />
        )}
        {limits?.enabled && (
          <Upload.Dragger
            multiple
            disabled={busy}
            showUploadList={false}
            accept={limits.formats
              .flatMap((f) => (f === 'jpg' ? ['.jpg', '.jpeg'] : [`.${f}`]))
              .join(',')}
            beforeUpload={(file, files) => {
              if (file === files[0]) void run(files);
              return false;
            }}
          >
            <p className="ant-upload-drag-icon">
              <UploadOutlined />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到这里</p>
            <p className="ant-upload-hint">
              {limits.formats.join('、').toUpperCase()} · 每批最多{' '}
              {limits.batch_limit} 个
            </p>
            <p className="ant-upload-hint">
              图片 ≤{' '}
              {Math.min(limits.image_max_size_mb, limits.file_max_size_mb)}{' '}
              MB，文档 ≤ {limits.file_max_size_mb} MB
            </p>
          </Upload.Dragger>
        )}
        {jobs.map((job, i) => (
          <div
            key={job.id}
            style={{ marginTop: 20, overflowWrap: 'anywhere' }}
          >
            {job.file.name} · {formatSize(job.file.size)}
            <Progress
              percent={job.percent}
              status={job.error ? 'exception' : undefined}
            />
            <Space>
              {job.error || job.status}
              {['等待中', '上传中'].includes(job.status) && (
                <Button type="link" onClick={() => job.controller.abort()}>
                  取消
                </Button>
              )}
              {!busy &&
                limits?.enabled &&
                ['失败', '已取消'].includes(job.status) && (
                  <Button type="link" onClick={() => run([job.file], i)}>
                    重试
                  </Button>
                )}
            </Space>
          </div>
        ))}
      </Drawer>
    </>
  );
}
