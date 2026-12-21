import { Area, Line, Pie } from '@ant-design/plots';
import {
  Button,
  Card,
  Col,
  Flex,
  Progress,
  Row,
  Statistic,
  Tag,
  Typography,
} from 'antd';
import dayjs from 'dayjs';
import { useEffect, useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import ChartFrame from '../components/ChartFrame';

function sample(time: number) {
  const t = time / 3000;
  return {
    timestamp: time,
    time: dayjs(time).format('HH:mm:ss'),
    交易额: Math.round(2800 + 820 * Math.sin(t / 4) + 490 * Math.cos(t * 2)),
  };
}
function initial() {
  const now = Date.now();
  return Array.from({ length: 36 }, (_, i) => sample(now - (35 - i) * 3000));
}
const channels = [
  { type: '线上商城', value: 54 },
  { type: '线下门店', value: 32 },
  { type: '其他渠道', value: 14 },
];
const resources = ['处理器', '内存', '存储'];
export default function Monitor() {
  const [points, setPoints] = useState(initial);
  const [running, setRunning] = useState(true);
  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(
      () => setPoints((prev) => [...prev.slice(1), sample(Date.now())]),
      3000,
    );
    return () => window.clearInterval(timer);
  }, [running]);
  const current = points[points.length - 1];
  const peak = Math.max(...points.map((p) => p.交易额));
  const total = points.reduce((sum, p) => sum + p.交易额, 0);
  return (
    <AdminPageContainer title={false}>
      <Flex vertical gap={16}>
        <Flex align="center" gap={8} wrap>
          <Typography.Text strong>活动监控</Typography.Text>
          <Tag color="blue">示例数据</Tag>
          <Typography.Text type="secondary">
            {running ? '每 3 秒刷新' : '已暂停'} · {current.time}
          </Typography.Text>
          <Button size="small" onClick={() => setRunning(!running)}>
            {running ? '暂停' : '继续'}
          </Button>
        </Flex>
        <Row gutter={[16, 16]}>
          <Col xs={24} xl={17}>
            <Card title="活动实时交易情况" style={{ height: '100%' }}>
              <Row gutter={[12, 12]} style={{ marginBottom: 24 }}>
                <Col xs={12} md={6}>
                  <Statistic title="区间交易额（元）" value={total} />
                </Col>
                <Col xs={12} md={6}>
                  <Statistic
                    title="目标完成率"
                    value={total / 1500}
                    precision={1}
                    suffix="%"
                  />
                </Col>
                <Col xs={12} md={6}>
                  <Statistic title="单次采样峰值" value={peak} />
                </Col>
                <Col xs={12} md={6}>
                  <Statistic
                    title="每秒交易额（元）"
                    value={Math.round(current.交易额 / 3)}
                  />
                </Col>
              </Row>
              <ChartFrame>
                <Area
                  height={340}
                  data={points}
                  xField="time"
                  yField="交易额"
                  shapeField="smooth"
                  style={{
                    fill: 'linear-gradient(-90deg, white 0%, #1677ff 100%)',
                    fillOpacity: 0.6,
                  }}
                />
              </ChartFrame>
            </Card>
          </Col>
          <Col xs={24} xl={7}>
            <Flex vertical gap={16}>
              <Card title="活动情况预测">
                <ChartFrame>
                  <Line
                    height={150}
                    data={Array.from({ length: 12 }, (_, i) =>
                      sample(current.timestamp + (i + 1) * 3000),
                    )}
                    xField="time"
                    yField="交易额"
                    shapeField="smooth"
                  />
                </ChartFrame>
              </Card>
              <Card title="优惠券核销率">
                <Flex justify="center">
                  <Progress
                    type="dashboard"
                    percent={82}
                    size={148}
                    strokeColor="#13c2c2"
                  />
                </Flex>
              </Card>
            </Flex>
          </Col>
        </Row>
        <Row gutter={[16, 16]}>
          <Col xs={24} lg={9}>
            <Card title="交易渠道占比">
              <ChartFrame>
                <Pie
                  data={channels}
                  height={205}
                  angleField="value"
                  colorField="type"
                  innerRadius={0.62}
                />
              </ChartFrame>
            </Card>
          </Col>
          <Col xs={24} lg={15}>
            <Card title="资源剩余" style={{ height: '100%' }}>
              <Row align="middle" style={{ minHeight: 205 }}>
                {resources.map((name, i) => (
                  <Col span={8} key={name}>
                    <Flex align="center" vertical gap={12}>
                      <Progress
                        type="circle"
                        size="small"
                        percent={[75, 48, 61][i]}
                        strokeColor={['#1677ff', '#13c2c2', '#8064db'][i]}
                      />
                      {name}
                    </Flex>
                  </Col>
                ))}
              </Row>
            </Card>
          </Col>
        </Row>
      </Flex>
    </AdminPageContainer>
  );
}
