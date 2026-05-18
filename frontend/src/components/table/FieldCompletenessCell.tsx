import { Button, Popover, Progress, Space, Typography } from "antd";

export type MissingFieldItem = { key: string; label: string; fixHint?: string };

export function FieldCompletenessCell(props: {
  percent: number;
  missing: MissingFieldItem[];
  onFix?: (fieldKey: string) => void;
}) {
  const content = (
    <div style={{ width: 320 }}>
      <Typography.Title level={5} style={{ marginTop: 0 }}>
        缺失字段
      </Typography.Title>
      {props.missing.length ? (
        <Space direction="vertical" style={{ width: "100%" }}>
          {props.missing.map((item) => (
            <Space key={item.key} style={{ display: "flex", justifyContent: "space-between" }}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <Typography.Text>{item.label}</Typography.Text>
                {item.fixHint ? (
                  <div>
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                      {item.fixHint}
                    </Typography.Text>
                  </div>
                ) : null}
              </div>
              <Button size="small" onClick={() => props.onFix?.(item.key)} disabled={!props.onFix}>
                AI修复
              </Button>
            </Space>
          ))}
        </Space>
      ) : (
        <Typography.Text type="secondary">无</Typography.Text>
      )}
    </div>
  );

  return (
    <Popover content={content} placement="right" trigger="click">
      <Space size={8} style={{ cursor: "pointer" }}>
        <Progress percent={props.percent} size="small" style={{ width: 120, margin: 0 }} />
        <Typography.Text type="secondary">
          缺{props.missing.length}项
        </Typography.Text>
      </Space>
    </Popover>
  );
}

