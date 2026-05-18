import { Button, Card, Empty, Space, Table, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { apiClient, type ExportPreviewResponse, type ProductImageResponse } from "../lib/api";
import { upsertExportPool } from "../lib/exportPool";
import { ProductImageCell } from "../components/table/ProductImageCell";
import { FieldCompletenessCell, type MissingFieldItem } from "../components/table/FieldCompletenessCell";
import { ImageGenerationDrawer } from "../components/table/ImageGenerationDrawer";
import { ImagePreviewModal } from "../components/table/ImagePreviewModal";

type MutationCandidateResponse = {
  id: number;
  raw_product_id: number;
  mutation_type: string | null;
  status: string | null;
  selected: boolean;
  preview: {
    mutation_name: string;
    mutation_type: string;
    difference_point: string;
    need_image_ai: boolean;
    can_use_four_grid_tile: boolean;
    estimated_text_cost: number;
    estimated_image_cost: number;
    risk_note: string;
    recommended_title: string;
  };
};

type GenerateSelectedMutationsResponse = {
  generated_count: number;
  estimated_text_cost: number;
  estimated_image_cost: number;
  listings: Array<{
    listing_product_id: number;
    parent_listing_id: number | null;
    title_cn: string | null;
    title_en: string | null;
    category_id: string | null;
    mutation_candidate_id: number;
  }>;
};

type ListingRow = GenerateSelectedMutationsResponse["listings"][number] & {
  images?: ProductImageResponse[];
  exportPreview?: ExportPreviewResponse | null;
  fourGridImagePath?: string | null;
};

function buildStorageUrl(path?: string | null): string {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  return path.startsWith("/") ? path : `/${path}`;
}

function imageTypeStatus(images: ProductImageResponse[] | undefined, imageType: string): "已有" | "缺失" {
  const hit = (images ?? []).some((img) => img.image_type === imageType && Boolean(img.image_path));
  return hit ? "已有" : "缺失";
}

function toMissingFromPreview(preview?: ExportPreviewResponse | null): MissingFieldItem[] {
  if (!preview) return [];
  const missingKeys = new Set(preview.missing_fields ?? []);
  const issues = preview.issues ?? [];
  return issues
    .filter((issue) => issue.severity === "error" || missingKeys.has(issue.field_key))
    .slice(0, 8)
    .map((issue) => ({
      key: issue.field_key,
      label: issue.field_label || issue.field_key,
      fixHint: issue.suggestion || issue.message,
    }));
}

export function LightMutationPage(props: {
  rawProductId: number | null;
  onBackToRaw: () => void;
  onGoExport: () => void;
}) {
  const [loading, setLoading] = useState(false);
  const [candidates, setCandidates] = useState<MutationCandidateResponse[]>([]);
  const [generated, setGenerated] = useState<GenerateSelectedMutationsResponse | null>(null);
  const [listingRows, setListingRows] = useState<ListingRow[]>([]);
  const [imageDrawerOpen, setImageDrawerOpen] = useState(false);
  const [activeListing, setActiveListing] = useState<ListingRow | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewUrls, setPreviewUrls] = useState<string[]>([]);

  useEffect(() => {
    if (!props.rawProductId) {
      setCandidates([]);
      setGenerated(null);
      setListingRows([]);
      return;
    }
    void (async () => {
      const rawProductId = props.rawProductId;
      if (rawProductId == null) return;
      setLoading(true);
      try {
        const resp = await apiClient.listMutationCandidates(rawProductId);
        const data = (await resp.json()) as MutationCandidateResponse[];
        setCandidates(data);
      } catch {
        setCandidates([]);
      } finally {
        setLoading(false);
      }
    })();
  }, [props.rawProductId]);

  const columns: ColumnsType<MutationCandidateResponse> = useMemo(
    () => [
      { title: "裂变名称", dataIndex: ["preview", "mutation_name"], width: 200 },
      { title: "类型", dataIndex: ["preview", "mutation_type"], width: 120 },
      { title: "差异点", dataIndex: ["preview", "difference_point"] },
      { title: "需要新图", dataIndex: ["preview", "need_image_ai"], width: 120, render: (v) => (v ? "是" : "否") },
      { title: "可复用四宫格", dataIndex: ["preview", "can_use_four_grid_tile"], width: 130, render: (v) => (v ? "是" : "否") },
      {
        title: "预计AI消耗",
        width: 140,
        render: (_, r) => `${r.preview.estimated_text_cost || 0}/${r.preview.estimated_image_cost || 0}`,
      },
      { title: "风险提示", dataIndex: ["preview", "risk_note"], width: 220, render: (v) => v || "-" },
      {
        title: "操作",
        key: "actions",
        width: 140,
        render: (_, r) => (
          <Button
            size="small"
            onClick={async () => {
              setLoading(true);
              try {
                await apiClient.selectMutationCandidate(r.id);
                const refreshed = await apiClient.listMutationCandidates(props.rawProductId!);
                setCandidates((await refreshed.json()) as MutationCandidateResponse[]);
              } catch (error) {
                message.error(`选择失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            {r.selected ? "已勾选" : "勾选"}
          </Button>
        ),
      },
    ],
    [props.rawProductId],
  );

  if (!props.rawProductId) {
    return (
      <Empty description="请先在【原始数据】选择一个商品进入裂变">
        <Button onClick={props.onBackToRaw}>返回原始数据</Button>
      </Empty>
    );
  }

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={12}>
      <Space style={{ width: "100%", justifyContent: "space-between" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          产品裂变
        </Typography.Title>
        <Space>
          <Button onClick={props.onBackToRaw}>返回</Button>
          <Button
            loading={loading}
            type="primary"
            onClick={async () => {
              setLoading(true);
              try {
                const resp = await apiClient.createMutationCandidates(props.rawProductId!);
                const data = (await resp.json()) as MutationCandidateResponse[];
                setCandidates(data);
                message.success("已生成裂变候选");
              } catch (error) {
                message.error(`生成裂变候选失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            生成裂变候选
          </Button>
          <Button
            disabled={!candidates.some((item) => item.selected)}
            loading={loading}
            onClick={async () => {
              setLoading(true);
              try {
                const resp = await apiClient.generateSelectedMutations();
                const data = (await resp.json()) as GenerateSelectedMutationsResponse;
                setGenerated(data);
                setListingRows(data.listings.map((item) => ({ ...item })));
                message.success(`已生成裂变商品：${data.generated_count}`);
              } catch (error) {
                message.error(`生成裂变商品失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            生成裂变商品
          </Button>
        </Space>
      </Space>

      <Card title="裂变候选表" loading={loading}>
        <Table rowKey="id" dataSource={candidates} columns={columns} pagination={{ pageSize: 10 }} />
      </Card>

      <Card title="裂变商品表" loading={loading}>
        {listingRows.length ? (
          <Table
            rowKey="listing_product_id"
            dataSource={listingRows}
            pagination={false}
            columns={[
              {
                title: "主图",
                width: 260,
                render: (_, r: ListingRow) => {
                  const main = (r.images ?? []).find((img) => img.image_type === "main" && img.image_path)?.image_path;
                  return <ProductImageCell src={main ?? r.fourGridImagePath ?? ""} count={(r.images ?? []).filter((img) => Boolean(img.image_path)).length} label={r.title_cn || r.title_en || ""} />;
                },
              },
              { title: "Listing ID", dataIndex: "listing_product_id", width: 120 },
              { title: "裂变标题", dataIndex: "title_cn" },
              { title: "英文标题", dataIndex: "title_en" },
              { title: "类目ID", dataIndex: "category_id", width: 120 },
              {
                title: "主图状态",
                width: 100,
                render: (_, r: ListingRow) => imageTypeStatus(r.images, "main"),
              },
              {
                title: "SKU图状态",
                width: 110,
                render: (_, r: ListingRow) => imageTypeStatus(r.images, "sku"),
              },
              {
                title: "详情图状态",
                width: 110,
                render: (_, r: ListingRow) => imageTypeStatus(r.images, "detail"),
              },
              {
                title: "尺寸图状态",
                width: 110,
                render: (_, r: ListingRow) => imageTypeStatus(r.images, "size"),
              },
              {
                title: "字段完整度",
                width: 220,
                render: (_, r: ListingRow) => {
                  const missing = toMissingFromPreview(r.exportPreview);
                  const percent = r.exportPreview ? Math.max(0, Math.min(100, 100 - missing.length * 10)) : 0;
                  return <FieldCompletenessCell percent={percent} missing={missing} onFix={() => message.info("TODO: 裂变页字段AI修复（跳到导出表格页更合适）")} />;
                },
              },
              { title: "错误数量", width: 100, align: "right", render: (_, r: ListingRow) => r.exportPreview?.issues?.length ?? "-" },
              {
                title: "操作",
                width: 360,
                render: (_, r: ListingRow) => (
                  <Space>
                    <Button
                      size="small"
                      onClick={async () => {
                        setLoading(true);
                        try {
                          const [imagesResp, previewResp] = await Promise.all([
                            apiClient.listListingImages(r.listing_product_id),
                            apiClient.previewExport({ listing_product_id: r.listing_product_id, platform: "temu", template_key: "non_apparel" }),
                          ]);
                          const images = (await imagesResp.json()) as ProductImageResponse[];
                          const exportPreview = (await previewResp.json()) as ExportPreviewResponse;
                          setListingRows((prev) =>
                            prev.map((row) =>
                              row.listing_product_id === r.listing_product_id ? { ...row, images, exportPreview } : row,
                            ),
                          );
                          message.success("已刷新图片/导出校验");
                        } catch (error) {
                          message.error(`刷新失败：${String(error)}`);
                        } finally {
                          setLoading(false);
                        }
                      }}
                    >
                      刷新校验
                    </Button>
                    <Button
                      size="small"
                      type="primary"
                      onClick={() => {
                        setActiveListing(r);
                        setImageDrawerOpen(true);
                      }}
                    >
                      生成图片
                    </Button>
                    <Button
                      size="small"
                      onClick={() => {
                        const urls = [
                          ...(r.fourGridImagePath ? [buildStorageUrl(r.fourGridImagePath)] : []),
                          ...(r.images ?? [])
                            .map((img) => img.image_path)
                            .filter((v): v is string => Boolean(v))
                            .map((p) => buildStorageUrl(p)),
                        ];
                        setPreviewUrls(urls);
                        setPreviewOpen(true);
                      }}
                      disabled={!r.fourGridImagePath && !(r.images ?? []).some((img) => img.image_path)}
                    >
                      预览图片
                    </Button>
                    <Button
                      size="small"
                      type="primary"
                      onClick={() => {
                        upsertExportPool({
                          listingProductId: r.listing_product_id,
                          rawProductId: props.rawProductId!,
                          mode: "light_mutation",
                          titleCn: r.title_cn,
                          titleEn: r.title_en,
                          categoryId: r.category_id,
                          createdAt: new Date().toISOString(),
                        });
                        message.success("已加入导出表格");
                        props.onGoExport();
                      }}
                    >
                      加入导出表格
                    </Button>
                  </Space>
                ),
              },
            ]}
          />
        ) : (
          <Typography.Text type="secondary">生成裂变商品后会出现在这里。</Typography.Text>
        )}
      </Card>

      <ImageGenerationDrawer
        open={imageDrawerOpen}
        onClose={() => setImageDrawerOpen(false)}
        listingProductId={activeListing?.listing_product_id ?? null}
        productTitle={activeListing?.title_cn ?? activeListing?.title_en ?? undefined}
        onGenerated={(payload) => {
          if (!activeListing) return;
          setListingRows((prev) =>
            prev.map((row) =>
              row.listing_product_id === activeListing.listing_product_id
                ? { ...row, fourGridImagePath: payload.fourGridImagePath ?? null }
                : row,
            ),
          );
        }}
      />

      <ImagePreviewModal open={previewOpen} title="裂变商品图片预览" urls={previewUrls} onClose={() => setPreviewOpen(false)} />
    </Space>
  );
}
