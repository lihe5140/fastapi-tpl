import { Area, Column, Pie } from '@ant-design/plots';
import {
  Card,
  Col,
  Flex,
  Progress,
  Row,
  Segmented,
  Statistic,
  Table,
  Tag,
  Typography,
} from 'antd';
import dayjs from 'dayjs';
import { useState } from 'react';
import AdminPageContainer from '@/components/AdminPageContainer';
import { formatNumber } from '@/utils/format';
import ChartFrame from '../ChartFrame';

const categories = [
  '家用电器',
  '食品饮料',
  '个护健康',
  '服饰箱包',
  '母婴产品',
  '其他',
];
const sales = [18450, 14710, 12340, 8750, 6390, 4210];
const visits = [2820, 2340, 1829, 1432, 1251, 965];
const totals = [
  { name: '总销售额', value: '¥ 64,850', footer: '日均销售额　¥ 2,162' },
  { name: '访问量', value: '10,637', footer: '日均访问量　355' },
  { name: '支付笔数', value: '1,268', footer: '转化率　11.92%' },
  { name: '运营活动效果', value: '78%', footer: '周同比　+12%' },
];
const daily = [
  28, 39, 25, 43, 31, 51, 48, 30, 51, 43, 34, 46, 33, 38, 21, 39, 53, 45, 41,
  36, 48, 58, 61, 42, 57, 37, 44, 59, 56, 68,
];

function trend(days: number, metric: string) {
  const values = daily.slice(-days);
  return values.map((v, index) => ({
    date: dayjs()
      .subtract(days - 1 - index, 'day')
      .format('MM-DD'),
    [metric]: metric === '销售额' ? v * 48 : Math.round(v * 7.5 + index * 2),
  }));
}

export default function Analysis() {
  const [metric, setMetric] = useState('销售额');
  const [days, setDays] = useState(30);
  const [channel, setChannel] = useState('全部');
  const ranking = metric === '销售额' ? sales : visits;
  const pie = categories.map((category, i) => {
    const online = Math.round(sales[i] * (0.35 + i * 0.07));
    return {
      category,
      value:
        channel === '线上'
          ? online
          : channel === '门店'
            ? sales[i] - online
            : sales[i],
    };
  });
  return (
    <AdminPageContainer title={false}>
      <Flex gap={16} vertical>
        <Flex align="center" gap={8}>
          <Typography.Text strong>经营分析</Typography.Text>
          <Tag color="blue">示例数据</Tag>
        </Flex>
        <Row gutter={[16, 16]}>
          {totals.map(({ name, value, footer }, index) => (
            <Col key={name} xs={24} sm={12} xl={6}>
              <Card>
                <Statistic title={name} value={value} />
                <Flex align="center" style={{ height: 72, marginBlock: 10 }}>
                  {index === 0 ? (
                    <Flex gap={24} wrap>
                      <span>
                        周同比{' '}
                        <Typography.Text type="success">▲ 12%</Typography.Text>
                      </span>
                      <span>
                        日同比{' '}
                        <Typography.Text type="danger">▼ 3%</Typography.Text>
                      </span>
                    </Flex>
                  ) : index === 3 ? (
                    <Progress
                      percent={78}
                      strokeColor={{ from: '#1677ff', to: '#52c41a' }}
                    />
                  ) : (
                    <div style={{ width: '100%' }}>
                      {index === 1 ? (
                        <ChartFrame>
                          <Area
                            height={62}
                            data={trend(14, '访问量')}
                            xField="date"
                            yField="访问量"
                            axis={false}
                            style={{ fill: '#8064db' }}
                            shapeField="smooth"
                            legend={false}
                          />
                        </ChartFrame>
                      ) : (
                        <ChartFrame>
                          <Column
                            height={62}
                            data={daily
                              .slice(-14)
                              .map((v, i) => ({
                                day: String(i + 1),
                                count: v,
                              }))}
                            xField="day"
                            yField="count"
                            axis={false}
                          />
                        </ChartFrame>
                      )}
                    </div>
                  )}
                </Flex>
                <Typography.Text type="secondary">{footer}</Typography.Text>
              </Card>
            </Col>
          ))}
        </Row>
        <Card>
          <Flex
            justify="space-between"
            wrap
            gap={12}
            style={{ marginBottom: 24 }}
          >
            <Segmented
              options={['销售额', '访问量']}
              value={metric}
              onChange={setMetric}
            />
            <Segmented
              options={[
                { label: '近 7 天', value: 7 },
                { label: '近 30 天', value: 30 },
              ]}
              value={days}
              onChange={setDays}
            />
          </Flex>
          <Row gutter={[32, 16]}>
            <Col xs={24} lg={17}>
              <Typography.Text strong>{metric}趋势</Typography.Text>
              <ChartFrame>
                <Column
                  key={metric}
                  height={280}
                  data={trend(days, metric)}
                  xField="date"
                  yField={metric}
                  style={{ radiusTopLeft: 3, radiusTopRight: 3 }}
                />
              </ChartFrame>
            </Col>
            <Col xs={24} lg={7}>
              <Typography.Text strong>近 30 天品类{metric}排名</Typography.Text>
              {categories.map((name, i) => (
                <Flex
                  key={name}
                  justify="space-between"
                  style={{ marginTop: 18 }}
                >
                  <span>
                    <Tag color={i < 3 ? 'blue' : undefined}>{i + 1}</Tag> {name}
                  </span>
                  <span>{formatNumber(ranking[i])}</span>
                </Flex>
              ))}
            </Col>
          </Row>
        </Card>
        <Row gutter={[16, 16]}>
          <Col xs={24} xl={12}>
            <Card title="线上热门搜索" style={{ height: '100%' }}>
              <Table
                size="small"
                pagination={false}
                rowKey="keyword"
                dataSource={[
                  '空气净化器',
                  '咖啡豆',
                  '蓝牙耳机',
                  '旅行箱',
                  '运动鞋',
                  '保温杯',
                ].map((keyword, i) => ({
                  keyword,
                  count: visits[i],
                  rank: i + 1,
                }))}
                columns={[
                  { title: '排名', dataIndex: 'rank' },
                  { title: '搜索关键词', dataIndex: 'keyword' },
                  {
                    title: '搜索次数',
                    dataIndex: 'count',
                    sorter: (a, b) => a.count - b.count,
                  },
                ]}
              />
            </Card>
          </Col>
          <Col xs={24} xl={12}>
            <Card
              title="销售额占比"
              extra={
                <Segmented
                  size="small"
                  options={['全部', '线上', '门店']}
                  value={channel}
                  onChange={setChannel}
                />
              }
            >
              <ChartFrame>
                <Pie
                  height={280}
                  data={pie}
                  angleField="value"
                  colorField="category"
                  innerRadius={0.58}
                  legend={{ color: { position: 'bottom' } }}
                />
              </ChartFrame>
            </Card>
          </Col>
        </Row>
      </Flex>
    </AdminPageContainer>
  );
}
