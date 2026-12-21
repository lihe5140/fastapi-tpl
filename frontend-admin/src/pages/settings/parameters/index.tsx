import {
  FileSearchOutlined,
  HistoryOutlined,
  MailOutlined,
  SafetyOutlined,
  SettingOutlined,
  TeamOutlined,
  UploadOutlined,
} from '@ant-design/icons';
import { brand } from '@root/config/brand';
import { useModel } from '@umijs/max';
import {
  Alert,
  Button,
  Card,
  Empty,
  Form,
  Menu,
  Modal,
  message,
  Popconfirm,
  Space,
  Tag,
  Typography,
} from 'antd';
import { useEffect, useRef, useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import { FormSkeleton, TreeSkeleton } from '@/components/Skeleton';
import { usePermissions } from '@/hooks/usePermissions';
import {
  adminRequest,
  backendError,
  getAdminModuleData,
  getPublicSettings,
} from '@/services/backend';
import ConfigFields from './components/ConfigFields';
import History from './components/History';
import TestMail from './components/TestMail';
import { type Detail, endpoint, type Group, type Values } from './types';
import './settings.css';

const icons: Record<string, React.ReactNode> = {
  basic: <SettingOutlined />,
  mail: <MailOutlined />,
  security: <SafetyOutlined />,
  user: <TeamOutlined />,
  log: <FileSearchOutlined />,
  upload: <UploadOutlined />,
};
const groupsPath = `${endpoint}/groups`;

export default function Parameters() {
  const formRef = useRef<import('antd').FormInstance<Values>>(null);
  const [groups, setGroups] = useState<Group[]>();
  const [selected, setSelected] = useState('');
  const [group, setGroup] = useState<Detail>();
  const [error, setError] = useState<string>();
  const [retry, setRetry] = useState(0);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [conflict, setConflict] = useState(false);
  const [history, setHistory] = useState(false);
  const { can } = usePermissions();
  const { setInitialState } = useModel('@@initialState');
  const editable = can(`system.config.${selected}.update`);
  const resettable = can(`system.config.${selected}.reset`);
  useEffect(() => {
    let active = true;
    setError(undefined);
    setDirty(false);
    setConflict(false);
    setGroup(undefined);
    const load = async () => {
      if (!selected) {
        const options = await getAdminModuleData<Group[]>(groupsPath);
        if (active) {
          setGroups(options);
          setSelected(options[0]?.code ?? '');
        }
        return;
      }
      const data = await getAdminModuleData<Detail>(
        `${groupsPath}/${selected}`,
      );
      if (active) setGroup(data);
    };
    load().catch((e) => {
      if (active) setError(backendError(e));
    });
    return () => {
      active = false;
    };
  }, [selected, retry]);

  const select = (code: string) => {
    if (code === selected || saving) return;
    if (!dirty) {
      setSelected(code);
      return;
    }
    Modal.confirm({
      title: '切换配置分组？',
      content: '当前分组有未保存的修改，切换后将丢失。',
      okText: '放弃修改',
      cancelText: '继续编辑',
      onOk: () => setSelected(code),
    });
  };
  const save = async (values?: Values) => {
    if (!group || saving || conflict || (values ? !editable : !resettable))
      return;
    const changes =
      values &&
      Object.fromEntries(
        Object.entries(values).filter(
          ([key, v]) =>
            !(key === 'smtp_password' && !v) &&
            !group.locked.includes(key) &&
            JSON.stringify(group.values[key]) !== JSON.stringify(v),
        ),
      );
    if (changes && !Object.keys(changes).length) {
      setDirty(false);
      message.info('配置没有变化');
      return;
    }
    setSaving(true);
    try {
      const data = await adminRequest<Detail>(
        `${groupsPath}/${group.code}${changes ? '' : '/reset'}`,
        {
          method: changes ? 'PUT' : 'POST',
          data: { revision: group.revision, values: changes },
        },
      );
      formRef.current?.setFieldsValue(data.values);
      setGroup(data);
      setDirty(false);
      if (data.code === 'basic') {
        const config = await getPublicSettings().catch(() => undefined);
        if (config) {
          await setInitialState((state) => ({
            ...state,
            publicSettings: config,
            settings: {
              ...state?.settings,
              title: config.system_name || brand.name,
              footerRender: config.footer_enabled ? undefined : false,
            },
          }));
        } else message.warning('配置已保存，请刷新页面获取最新品牌信息。');
      }
      message.success(changes ? '配置已保存' : '已恢复默认配置');
    } catch (e) {
      if ((e as { response?: { status: number } }).response?.status === 409)
        setConflict(true);
      else message.error(backendError(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <AdminPageContainer className="config-page" title={false}>
      <div className="config-layout">
        <Card className="config-sidebar">
          {!groups && !error && <TreeSkeleton />}
          <Menu
            mode="inline"
            selectedKeys={[selected]}
            onClick={({ key }) => select(key)}
            items={groups?.map(({ label, code }) => ({
              label,
              key: code,
              icon: icons[code] ?? <SettingOutlined />,
            }))}
          />
        </Card>
        <Card className="config-body">
          {error ? (
            <Alert
              type="error"
              title={error}
              action={
                <Button onClick={() => setRetry((r) => r + 1)}>重试</Button>
              }
            />
          ) : groups?.length === 0 ? (
            <Empty description="暂无可查看的配置" />
          ) : !group ? (
            <FormSkeleton />
          ) : (
            <>
              <header className="config-heading">
                <Space>
                  <Typography.Title level={4}>{group.label}</Typography.Title>
                  {!editable && !resettable && <Tag>只读</Tag>}
                </Space>
                {can('system.config.history') && (
                  <Button
                    icon={<HistoryOutlined />}
                    onClick={() => setHistory(true)}
                  >
                    变更记录
                  </Button>
                )}
              </header>
              {conflict && (
                <Alert
                  type="warning"
                  showIcon
                  title="配置已被其他管理员修改，请重新加载后再编辑。"
                  action={
                    <Button onClick={() => setRetry((n) => n + 1)}>
                      重新加载
                    </Button>
                  }
                />
              )}
              <Form<Values>
                key={`${group.code}:${group.revision}`}
                ref={formRef}
                initialValues={group.values}
                onFinish={save}
                onValuesChange={() => setDirty(true)}
                colon={false}
                variant="outlined"
                labelCol={{ sm: { flex: '144px' } }}
                wrapperCol={{ sm: { flex: 1 } }}
              >
                <ConfigFields
                  group={group}
                  readOnly={!editable || saving || conflict}
                />
                {(editable || resettable) && (
                  <Form.Item label=" ">
                    <Space wrap>
                      {editable && (
                        <Button
                          type="primary"
                          htmlType="submit"
                          loading={saving}
                          disabled={conflict || !dirty}
                        >
                          保存配置
                        </Button>
                      )}
                      {resettable && (
                        <Popconfirm
                          title={`恢复${group.label}的默认值？`}
                          description={
                            group.code === 'mail'
                              ? '将关闭邮件服务并清除已保存的授权密码和自定义配置。'
                              : '当前分组的自定义值将被清除，部署锁定项不受影响。'
                          }
                          okText="恢复默认"
                          onConfirm={() => save()}
                        >
                          <Button
                            disabled={
                              conflict || saving || !group.overridden.length
                            }
                          >
                            恢复默认
                          </Button>
                        </Popconfirm>
                      )}
                    </Space>
                  </Form.Item>
                )}
              </Form>
              {group.code === 'mail' &&
                group.values.enabled === true &&
                can('system.config.mail.test') && (
                  <TestMail
                    key={group.revision}
                    revision={group.revision}
                    disabled={dirty || saving || conflict}
                  />
                )}
              {history && (
                <History group={group} close={() => setHistory(false)} />
              )}
            </>
          )}
        </Card>
      </div>
    </AdminPageContainer>
  );
}
