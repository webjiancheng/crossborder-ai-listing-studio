import { Button, Drawer, Space, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";

import type { ExportPreviewResponse } from "../../lib/api";

export function ExportErrorDrawer(props: {
  open: boolean;
  preview: ExportPreviewResponse | null;
  onClose: () => void;
  onFixField?: (fieldKey: string, skuId: number | null) => void;
}) {
  const issues = props.preview?.issues ?? [];
  const columns: ColumnsType<ExportPreviewResponse["issues"][number]> = [
    {
      title: "严重度",
      dataIndex: "severity",
      width: 100,
      render: (v) => <Tag color={v === "error" ? "error" : v === "warning" ? "warning" : "default"}>{String(v)}</Tag>,
    },
    { title: "模板字段", dataIndex: "field_label", width: 200 },
    { title: "字段Key", dataIndex: "field_key", width: 140 },
    { title: "系统字段", dataIndex: "source_path", width: 220 },
    { title: "SKU ID", dataIndex: "sku_id", width: 100, render: (v) => (v == null ? "-" : String(v)) },
    { title: "SKU", dataIndex: "sku_code", width: 140, render: (v) => v || "-" },
    { title: "错误原因", dataIndex: "message" },
    { title: "修复建议", dataIndex: "suggestion", width: 220, render: (v) => v || "-" },
    {
      title: "操作",
      width: 120,
      render: (_, row) => (
        <Button size="small" onClick={() => props.onFixField?.(row.field_key, row.sku_id)}>
          AI修复
        </Button>
      ),
    },
  ];

  return (
    <Drawer open={props.open} title="导出错误定位" onClose={props.onClose} width={980} destroyOnClose>
      {props.preview ? (
        <Space direction="vertical" style={{ width: "100%" }}>
          <Typography.Text type="secondary">
            定位到：Listing #{props.preview.listing_product_id}（支持 SKU 级别定位）
          </Typography.Text>
          <Table rowKey={(row) => `${row.field_key}-${row.sku_id ?? "spu"}`} size="small" dataSource={issues} columns={columns} pagination={{ pageSize: 10 }} />
        </Space>
      ) : (
        <Typography.Text type="secondary">无预览数据</Typography.Text>
      )}
    </Drawer>
  );
}
