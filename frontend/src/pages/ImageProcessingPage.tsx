import { Button, Card, Space, Table, Tabs, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { apiClient, type ProductImageResponse, type RawProductResponse } from "../lib/api";
import { listExportPool } from "../lib/exportPool";
import { ProductImageCell } from "../components/table/ProductImageCell";
import { ImagePreviewModal } from "../components/table/ImagePreviewModal";

function parseJson<T>(value: string | null | undefined): T | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

function collectRawImageUrls(product: RawProductResponse): string[] {
  const attributes = parseJson<{
    main_images?: string[];
    carousel_images?: string[];
    sku_images?: string[];
    detail_images?: string[];
    size_chart_images?: string[];
  }>(product.raw_attributes_json);
  const rawImages = parseJson<string[]>(product.raw_images_json) ?? [];
  const merged = [
    ...(attributes?.main_images ?? []),
    ...(attributes?.carousel_images ?? []),
    ...(attributes?.sku_images ?? []),
    ...(attributes?.detail_images ?? []),
    ...(attributes?.size_chart_images ?? []),
    ...rawImages,
  ];
  const uniq = Array.from(new Set(merged.filter(Boolean)));
  return uniq.map((item) => (item.startsWith("/") || /^https?:\/\//i.test(item) ? item : `/${item}`));
}

function pickMainImage(product: RawProductResponse): string {
  const attributes = parseJson<{ main_image?: string; main_images?: string[] }>(product.raw_attributes_json);
  const rawImages = parseJson<string[]>(product.raw_images_json) ?? [];
  return attributes?.main_image || attributes?.main_images?.[0] || rawImages[0] || "";
}

function groupListingImages(images: ProductImageResponse[]): Record<string, string[]> {
  const grouped: Record<string, string[]> = {};
  for (const img of images) {
    const key = img.image_type || "unknown";
    const path = img.image_path ? (img.image_path.startsWith("/") || /^https?:\/\//i.test(img.image_path) ? img.image_path : `/${img.image_path}`) : null;
    if (!path) continue;
    grouped[key] ??= [];
    grouped[key].push(path);
  }
  return grouped;
}

export function ImageProcessingPage() {
  const [loading, setLoading] = useState(false);
  const [rawRows, setRawRows] = useState<RawProductResponse[]>([]);
  const [listingRows, setListingRows] = useState<Array<{ listingProductId: number; images: ProductImageResponse[] }>>(
    [],
  );
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewUrls, setPreviewUrls] = useState<string[]>([]);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      try {
        const response = await apiClient.listRawProducts();
        setRawRows((await response.json()) as RawProductResponse[]);
      } catch (error) {
        message.error(`加载原始图片失败：${String(error)}`);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const rawColumns: ColumnsType<RawProductResponse> = useMemo(
    () => [
      {
        title: "主图",
        width: 240,
        render: (_, record) => <ProductImageCell src={pickMainImage(record)} count={collectRawImageUrls(record).length} label={record.raw_title || ""} />,
      },
      { title: "来源平台", dataIndex: "source_platform", width: 120, render: (v) => v || "-" },
      { title: "ID", dataIndex: "id", width: 80 },
      {
        title: "操作",
        width: 160,
        render: (_, record) => (
          <Button
            size="small"
            onClick={() => {
              setPreviewUrls(collectRawImageUrls(record));
              setPreviewOpen(true);
            }}
          >
            预览全部
          </Button>
        ),
      },
    ],
    [],
  );

  const listingColumns: ColumnsType<{ listingProductId: number; images: ProductImageResponse[] }> = useMemo(
    () => [
      { title: "Listing ID", dataIndex: "listingProductId", width: 120 },
      {
        title: "图片概览",
        render: (_, record) => {
          const grouped = groupListingImages(record.images);
          const first = record.images.find((img) => Boolean(img.image_path))?.image_path || "";
          const hint = Object.entries(grouped)
            .map(([k, arr]) => `${k}:${arr.length}`)
            .slice(0, 4)
            .join("  ");
          return <ProductImageCell src={first} count={record.images.length} label={hint || "无已落盘图片"} />;
        },
      },
      {
        title: "操作",
        width: 160,
        render: (_, record) => (
          <Button
            size="small"
            onClick={() => {
              const urls = record.images
                .map((img) => img.image_path)
                .filter((v): v is string => Boolean(v))
                .map((p) => (p.startsWith("/") || /^https?:\/\//i.test(p) ? p : `/${p}`));
              setPreviewUrls(urls);
              setPreviewOpen(true);
            }}
            disabled={!record.images.some((img) => img.image_path)}
          >
            预览全部
          </Button>
        ),
      },
    ],
    [],
  );

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={12}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        图片处理
      </Typography.Title>
      <Tabs
        items={[
          {
            key: "raw",
            label: "原始图片",
            children: (
              <Card>
                <Typography.Paragraph type="secondary" style={{ marginTop: 0 }}>
                  这里展示插件采集回来的原始图片（可预览）。AI生成图片从【精细化/裂变】的表格触发。
                </Typography.Paragraph>
                <Table rowKey="id" loading={loading} dataSource={rawRows} columns={rawColumns} pagination={{ pageSize: 10 }} />
              </Card>
            ),
          },
          {
            key: "listing",
            label: "上架图片",
            children: (
              <Card>
                <Space style={{ width: "100%", justifyContent: "space-between" }}>
                  <Typography.Text type="secondary">
                    来自已加入导出表格的 Listing（/api/listings/{`{id}`}/images）。可预览已生成的图片资源。
                  </Typography.Text>
                  <Button
                    onClick={async () => {
                      const pool = listExportPool();
                      const listingIds = Array.from(new Set(pool.map((item) => item.listingProductId)));
                      if (!listingIds.length) {
                        message.info("请先在精细化/裂变里生成 Listing 并加入导出表格");
                        return;
                      }
                      setLoading(true);
                      try {
                        const results = await Promise.all(
                          listingIds.map(async (id) => {
                            const resp = await apiClient.listListingImages(id);
                            const images = (await resp.json()) as ProductImageResponse[];
                            return { listingProductId: id, images };
                          }),
                        );
                        setListingRows(results);
                      } catch (error) {
                        message.error(`加载上架图片失败：${String(error)}`);
                      } finally {
                        setLoading(false);
                      }
                    }}
                  >
                    刷新
                  </Button>
                </Space>
                <div style={{ marginTop: 12 }}>
                  <Table rowKey="listingProductId" loading={loading} dataSource={listingRows} columns={listingColumns} pagination={{ pageSize: 10 }} />
                </div>
              </Card>
            ),
          },
        ]}
      />

      <ImagePreviewModal open={previewOpen} title="图片预览" urls={previewUrls} onClose={() => setPreviewOpen(false)} />
    </Space>
  );
}
