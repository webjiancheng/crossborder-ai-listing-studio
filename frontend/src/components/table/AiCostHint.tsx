import { InfoCircleOutlined } from "@ant-design/icons";
import { Space, Tooltip, Typography } from "antd";

export function AiCostHint(props: { hint: string }) {
  return (
    <Tooltip title={props.hint}>
      <Space size={6} style={{ cursor: "help" }}>
        <InfoCircleOutlined />
        <Typography.Text type="secondary">预计消耗</Typography.Text>
      </Space>
    </Tooltip>
  );
}

