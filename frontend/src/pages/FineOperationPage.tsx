import { Button, Card, Descriptions, Divider, Empty, Space, Table, Tabs, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { apiClient, type FineOperationPreviewResponse, type FineOperationResponse } from "../lib/api";
import { AiCostHint } from "../components/table/AiCostHint";
import { FieldCompletenessCell, type MissingFieldItem } from "../components/table/FieldCompletenessCell";
import { ProductImageCell } from "../components/table/ProductImageCell";
import { ImageGenerationDrawer } from "../components/table/ImageGenerationDrawer";
import { upsertExportPool } from "../lib/exportPool";

type SkuRow = NonNullable<FineOperationPreviewResponse["sku_preview"]>[number];

function buildStorageUrl(path?: string | null): string {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  return path.startsWith("/") ? path : `/${path}`;
}

export function FineOperationPage(props: {
  rawProductId: number | null;
  onBackToRaw: () => void;
  onGoExport: () => void;
}) {
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState<FineOperationPreviewResponse | null>(null);
  const [runResult, setRunResult] = useState<FineOperationResponse | null>(null);
  const [gridImagePath, setGridImagePath] = useState<string | null>(null);
  const [imageDrawerOpen, setImageDrawerOpen] = useState(false);

  useEffect(() => {
    if (!props.rawProductId) {
      setPreview(null);
      setRunResult(null);
      return;
    }
    void (async () => {
      const rawProductId = props.rawProductId;
      if (rawProductId == null) return;
      setLoading(true);
      try {
        const response = await apiClient.getFineOperationPreview(rawProductId);
        const data = (await response.json()) as FineOperationPreviewResponse;
        setPreview(data);
        setRunResult(null);
        setGridImagePath(null);
      } catch (error) {
        message.error(`加载精细化预览失败：${String(error)}`);
      } finally {
        setLoading(false);
      }
    })();
  }, [props.rawProductId]);

  const missingFields: MissingFieldItem[] = useMemo(() => {
    const precheck = preview?.precheck;
    if (!precheck) return [];
    const missing: MissingFieldItem[] = [];
    if (!precheck.has_category_id) missing.push({ key: "category_id", label: "类目ID", fixHint: "重新匹配类目或手动选择" });
    if (!precheck.has_title) missing.push({ key: "title", label: "标题", fixHint: "AI生成/手动编辑" });
    if (!precheck.has_skus) missing.push({ key: "skus", label: "SKU", fixHint: "整理SKU结构" });
    if (!precheck.has_images) missing.push({ key: "images", label: "主图/轮播图", fixHint: "生成四宫格或生成图片" });
    if (!precheck.has_cost) missing.push({ key: "price", label: "成本/价格", fixHint: "补充原始价格或估算" });
    return missing;
  }, [preview]);

  const completenessPercent = useMemo(() => {
    const precheck = preview?.precheck;
    if (!precheck) return 0;
    const checks = [precheck.has_category_id, precheck.has_title, precheck.has_skus, precheck.has_images, precheck.has_cost];
    const ok = checks.filter(Boolean).length;
    return Math.round((ok / checks.length) * 100);
  }, [preview]);

  const skuColumns: ColumnsType<SkuRow> = useMemo(
    () => [
      { title: "SKU编码", dataIndex: "sku_code", width: 160, render: (v) => v || "-" },
      { title: "规格1", dataIndex: "spec_value_1", width: 160, render: (v) => v || "-" },
      { title: "规格2", dataIndex: "spec_value_2", width: 160, render: (v) => v || "-" },
      { title: "进价", dataIndex: "purchase_price", width: 100, align: "right", render: (v) => (v == null ? "-" : String(v)) },
      { title: "建议售价", dataIndex: "suggested_price", width: 110, align: "right", render: (v) => (v == null ? "-" : String(v)) },
      { title: "库存", dataIndex: "stock", width: 90, align: "right", render: (v) => (v == null ? "-" : String(v)) },
      {
        title: "操作",
        key: "actions",
        width: 160,
        render: () => (
          <Space>
            <Button size="small" disabled>
              生成SKU图
            </Button>
            <Button size="small" disabled>
              生成尺寸图
            </Button>
          </Space>
        ),
      },
    ],
    [],
  );

  if (!props.rawProductId) {
    return (
      <Empty description="请先在【原始数据】选择一个商品进入精细化">
        <Button onClick={props.onBackToRaw}>返回原始数据</Button>
      </Empty>
    );
  }

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={12}>
      <Space style={{ width: "100%", justifyContent: "space-between" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          产品精细化
        </Typography.Title>
        <Space>
          <Button onClick={props.onBackToRaw}>返回</Button>
          <Button
            loading={loading}
            onClick={async () => {
              if (!props.rawProductId) return;
              setLoading(true);
              try {
                await apiClient.matchCategory(props.rawProductId);
                message.success("已触发类目匹配");
                const refreshed = await apiClient.getFineOperationPreview(props.rawProductId);
                setPreview((await refreshed.json()) as FineOperationPreviewResponse);
              } catch (error) {
                message.error(`类目匹配失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            重新匹配类目
          </Button>
          <Button
            type="primary"
            loading={loading}
            onClick={async () => {
              if (!props.rawProductId) return;
              setLoading(true);
              try {
                const response = await apiClient.runFineOperation(props.rawProductId);
                const data = (await response.json()) as FineOperationResponse;
                setRunResult(data);
                message.success(`已生成精细化商品（Listing #${data.listing_product_id}）`);
              } catch (error) {
                message.error(`精细化失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            一键精细化
          </Button>
          <Button
            disabled={!runResult?.listing_product_id}
            onClick={() => {
              if (!runResult) return;
              upsertExportPool({
                listingProductId: runResult.listing_product_id,
                rawProductId: runResult.raw_product_id,
                mode: "fine_operation",
                titleCn: runResult.title_cn,
                titleEn: runResult.title_en,
                categoryId: runResult.category_id,
                createdAt: new Date().toISOString(),
              });
              message.success("已加入导出表格");
              props.onGoExport();
            }}
          >
            加入导出表格
          </Button>
        </Space>
      </Space>

      <Space align="start" size={12} style={{ width: "100%" }}>
        <Card title="字段完整度" style={{ flex: 1, minWidth: 360 }} loading={loading}>
          <FieldCompletenessCell
            percent={completenessPercent}
            missing={missingFields}
            onFix={(fieldKey) => message.info(`TODO: 针对字段 ${fieldKey} 做AI修复流程`)}
          />
          <Divider />
          <Descriptions column={1} size="small">
            <Descriptions.Item label="类目ID">{preview?.category_id || "-"}</Descriptions.Item>
            <Descriptions.Item label="预计消耗">
              <AiCostHint hint={`文本AI 1次（预览/精细化），图片AI按选择类型计费`} />
            </Descriptions.Item>
          </Descriptions>
        </Card>

        <Card title="精细化内容" style={{ flex: 2, minWidth: 520 }} loading={loading}>
          <Tabs
            items={[
              {
                key: "basic",
                label: "基础信息",
                children: (
                  <Descriptions column={1} size="small">
                    <Descriptions.Item label="推荐中文标题">{preview?.title_candidates.recommended_title_cn || "-"}</Descriptions.Item>
                    <Descriptions.Item label="推荐英文标题">{preview?.title_candidates.recommended_title_en || "-"}</Descriptions.Item>
                    <Descriptions.Item label="主关键词">{preview?.title_candidates.main_keyword || "-"}</Descriptions.Item>
                    <Descriptions.Item label="SEO关键词">{preview?.title_candidates.seo_keywords?.join(", ") || "-"}</Descriptions.Item>
                  </Descriptions>
                ),
              },
              {
                key: "sku",
                label: "SKU价格",
                children: (
                  <Table
                    rowKey="sku_code"
                    size="small"
                    dataSource={preview?.sku_preview ?? []}
                    columns={skuColumns}
                    pagination={false}
                  />
                ),
              },
              {
                key: "desc",
                label: "标题描述",
                children: (
                  <>
                    <Typography.Text type="secondary">描述预览</Typography.Text>
                    <Typography.Paragraph style={{ whiteSpace: "pre-wrap", marginTop: 8 }}>
                      {preview?.description_preview.description || "-"}
                    </Typography.Paragraph>
                  </>
                ),
              },
              {
                key: "export",
                label: "导出字段",
                children: (
                  <Typography.Text type="secondary">
                    导出字段最终由 ExportFieldConfig 决定，缺失项会在【导出表格】中定位到 SKU/模板字段。
                  </Typography.Text>
                ),
              },
            ]}
          />
        </Card>

        <Card title="图片处理" style={{ flex: 1, minWidth: 360 }} loading={loading}>
          <Space direction="vertical" style={{ width: "100%" }} size={10}>
            <Button
              disabled={!runResult?.listing_product_id}
              type="primary"
              onClick={() => setImageDrawerOpen(true)}
            >
              生成图片
            </Button>
            {gridImagePath ? (
              <ProductImageCell src={buildStorageUrl(gridImagePath)} count={4} label="四宫格预览" size={96} />
            ) : (
              <Typography.Text type="secondary">主图/SKU图/详情图/尺寸图：从表格触发生成面板（下一步接入）。</Typography.Text>
            )}
          </Space>
        </Card>
      </Space>
      <ImageGenerationDrawer
        open={imageDrawerOpen}
        onClose={() => setImageDrawerOpen(false)}
        listingProductId={runResult?.listing_product_id ?? null}
        productTitle={runResult?.title_cn ?? preview?.title_candidates.recommended_title_cn ?? undefined}
        fourGridPrompt={(preview?.image_strategy as any)?.four_grid_prompt as string | undefined}
        skuPrompts={(preview?.image_strategy as any)?.sku_image_plan as string[] | undefined}
        sizePrompt={(preview?.image_strategy as any)?.size_image_plan as string | undefined}
        onGenerated={(payload) => setGridImagePath(payload.fourGridImagePath ?? null)}
      />
    </Space>
  );
}
