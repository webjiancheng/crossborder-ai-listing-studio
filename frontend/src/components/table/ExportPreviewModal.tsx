import { Descriptions, Modal, Table, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";

import type { ExportPreviewResponse } from "../../lib/api";

export function ExportPreviewModal(props: {
  open: boolean;
  preview: ExportPreviewResponse | null;
  onClose: () => void;
}) {
  const columns: ColumnsType<{ key: string; value: unknown }> = [
    { title: "字段", dataIndex: "key", width: 260 },
    { title: "示例值", dataIndex: "value", render: (v) => (v == null ? "-" : typeof v === "string" ? v : JSON.stringify(v)) },
  ];
  const rows = props.preview ? Object.entries(props.preview.sample_row ?? {}).map(([key, value]) => ({ key, value })) : [];

  return (
    <Modal open={props.open} title="导出预览" onCancel={props.onClose} footer={null} width={980}>
      {props.preview ? (
        <>
          <Descriptions size="small" column={3}>
            <Descriptions.Item label="Listing ID">{props.preview.listing_product_id}</Descriptions.Item>
            <Descriptions.Item label="平台">{props.preview.platform}</Descriptions.Item>
            <Descriptions.Item label="模板">{props.preview.template_key}</Descriptions.Item>
            <Descriptions.Item label="商品数">{props.preview.product_count}</Descriptions.Item>
            <Descriptions.Item label="SKU数">{props.preview.sku_count}</Descriptions.Item>
            <Descriptions.Item label="问题数">{props.preview.issues.length}</Descriptions.Item>
          </Descriptions>
          <Typography.Title level={5}>样例行</Typography.Title>
          <Table rowKey="key" size="small" dataSource={rows} columns={columns} pagination={{ pageSize: 8 }} />
        </>
      ) : (
        <Typography.Text type="secondary">无预览数据</Typography.Text>
      )}
    </Modal>
  );
}

