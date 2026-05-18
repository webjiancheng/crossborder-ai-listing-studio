import { Button, Card, Space, Table, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { apiClient, type ExportPreviewResponse } from "../lib/api";
import { listExportPool, removeFromExportPool, type ExportPoolItem } from "../lib/exportPool";
import { FieldCompletenessCell, type MissingFieldItem } from "../components/table/FieldCompletenessCell";
import { ExportErrorDrawer } from "../components/table/ExportErrorDrawer";
import { ExportPreviewModal } from "../components/table/ExportPreviewModal";

type Row = ExportPoolItem & {
  preview?: ExportPreviewResponse | null;
};

function toMissingFromPreview(preview?: ExportPreviewResponse | null): MissingFieldItem[] {
  if (!preview) return [];
  const missingKeys = new Set(preview.missing_fields ?? []);
  const issues = preview.issues ?? [];
  const derived = issues
    .filter((issue) => issue.severity === "error" || missingKeys.has(issue.field_key))
    .slice(0, 8)
    .map((issue) => ({
      key: issue.field_key,
      label: issue.field_label || issue.field_key,
      fixHint: issue.suggestion || issue.message,
    }));
  return derived;
}

export function ExportCenterPage() {
  const [loading, setLoading] = useState(false);
  const [rows, setRows] = useState<Row[]>([]);
  const [errorDrawerOpen, setErrorDrawerOpen] = useState(false);
  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [activePreview, setActivePreview] = useState<ExportPreviewResponse | null>(null);

  useEffect(() => {
    const seed = listExportPool().map((item) => ({ ...item, preview: null }));
    setRows(seed);
    void (async () => {
      if (!seed.length) return;
      setLoading(true);
      try {
        const previews = await Promise.all(
          seed.map(async (item) => {
            const resp = await apiClient.previewExport({ listing_product_id: item.listingProductId, platform: "temu", template_key: "non_apparel" });
            const data = (await resp.json()) as ExportPreviewResponse;
            return { listingProductId: item.listingProductId, preview: data };
          }),
        );
        setRows((prev) =>
          prev.map((row) => {
            const match = previews.find((p) => p.listingProductId === row.listingProductId);
            return match ? { ...row, preview: match.preview } : row;
          }),
        );
      } catch (error) {
        message.error(`加载导出预览失败：${String(error)}`);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const columns: ColumnsType<Row> = useMemo(
    () => [
      { title: "Listing ID", dataIndex: "listingProductId", width: 120 },
      { title: "商品标题", width: 260, render: (_, r) => r.titleCn || r.titleEn || "-" },
      { title: "类目ID", dataIndex: "categoryId", width: 140, render: (v) => v || "-" },
      { title: "SKU数量", width: 100, align: "right", render: (_, r) => r.preview?.sku_count ?? "-" },
      {
        title: "字段完整度",
        width: 220,
        render: (_, r) => {
          const missing = toMissingFromPreview(r.preview);
          const percent = r.preview ? Math.max(0, Math.min(100, 100 - missing.length * 10)) : 0;
          return <FieldCompletenessCell percent={percent} missing={missing} onFix={() => message.info("TODO: 按字段触发AI修复")} />;
        },
      },
      { title: "错误数量", width: 100, align: "right", render: (_, r) => r.preview?.issues?.length ?? "-" },
      {
        title: "操作",
        width: 360,
        render: (_, r) => (
          <Space>
            <Button
              size="small"
              onClick={() => {
                setActivePreview(r.preview ?? null);
                setPreviewModalOpen(true);
              }}
              disabled={!r.preview}
            >
              导出预览
            </Button>
            <Button
              size="small"
              onClick={() => {
                setActivePreview(r.preview ?? null);
                setErrorDrawerOpen(true);
              }}
              disabled={!r.preview}
            >
              查看错误
            </Button>
            <Button
              size="small"
              type="primary"
              onClick={async () => {
                setLoading(true);
                try {
                  const resp = await apiClient.createExportJob({ listing_product_id: r.listingProductId, platform: "temu", template_key: "non_apparel" });
                  const data = (await resp.json()) as { export_path?: string | null; status?: string | null };
                  message.success(`已导出：${data.export_path || data.status || "ok"}`);
                } catch (error) {
                  message.error(`导出失败：${String(error)}`);
                } finally {
                  setLoading(false);
                }
              }}
              disabled={!r.preview || (r.preview.issues?.length ?? 0) > 0}
            >
              导出
            </Button>
            <Button
              size="small"
              danger
              onClick={() => {
                removeFromExportPool(r.listingProductId);
                setRows((prev) => prev.filter((row) => row.listingProductId !== r.listingProductId));
              }}
            >
              移除
            </Button>
          </Space>
        ),
      },
    ],
    [],
  );

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={12}>
      <Space style={{ width: "100%", justifyContent: "space-between" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          导出表格
        </Typography.Title>
        <Typography.Text type="secondary">导出前校验 + 错误定位 + AI按字段修复</Typography.Text>
      </Space>

      <Card>
        <Table rowKey="listingProductId" loading={loading} dataSource={rows} columns={columns} pagination={{ pageSize: 10 }} />
      </Card>

      <ExportErrorDrawer
        open={errorDrawerOpen}
        preview={activePreview}
        onClose={() => setErrorDrawerOpen(false)}
        onFixField={(fieldKey) => message.info(`TODO: 按字段 ${fieldKey} 触发 AI 修复（类目/标题/图片/SKU/包装清单）`)}
      />
      <ExportPreviewModal open={previewModalOpen} preview={activePreview} onClose={() => setPreviewModalOpen(false)} />
    </Space>
  );
}

