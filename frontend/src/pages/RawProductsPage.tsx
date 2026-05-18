import { Button, Dropdown, Space, Table, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState, type Key } from "react";

import { apiClient, type RawProductResponse } from "../lib/api";
import { ProductImageCell } from "../components/table/ProductImageCell";
import { ProductStatusTag } from "../components/table/ProductStatusTag";
import { ProductDetailDrawer } from "../components/table/ProductDetailDrawer";
import { ImagePreviewModal } from "../components/table/ImagePreviewModal";

function parseJson<T>(value: string | null | undefined): T | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

function pickMainImage(product: RawProductResponse): string {
  const attributes = parseJson<{ main_image?: string; main_images?: string[] }>(product.raw_attributes_json);
  const rawImages = parseJson<string[]>(product.raw_images_json) ?? [];
  return attributes?.main_image || attributes?.main_images?.[0] || rawImages[0] || "";
}

function countImages(product: RawProductResponse): number {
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
  return new Set(merged.filter(Boolean)).size;
}

function countSkus(product: RawProductResponse): number {
  const skuPayload = parseJson<{ sku_images?: string[]; sku_text?: string }>(product.raw_skus_json);
  const attributes = parseJson<{ sku_images?: string[] }>(product.raw_attributes_json);
  return skuPayload?.sku_images?.length ?? attributes?.sku_images?.length ?? 0;
}

function collectAllImageUrls(product: RawProductResponse): string[] {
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

export type RawProductsPageAction =
  | { type: "fine"; rawProductId: number }
  | { type: "mutation"; rawProductId: number };

export function RawProductsPage(props: { onAction: (action: RawProductsPageAction) => void }) {
  const [loading, setLoading] = useState(false);
  const [rows, setRows] = useState<RawProductResponse[]>([]);
  const [selectedRowKeys, setSelectedRowKeys] = useState<Key[]>([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerProduct, setDrawerProduct] = useState<RawProductResponse | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewUrls, setPreviewUrls] = useState<string[]>([]);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      try {
        const response = await apiClient.listRawProducts();
        const data = (await response.json()) as RawProductResponse[];
        setRows(data);
      } catch (error) {
        message.error(`加载失败：${String(error)}`);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const columns: ColumnsType<RawProductResponse> = useMemo(
    () => [
      {
        title: "主图",
        dataIndex: "raw_images_json",
        width: 260,
        render: (_, record) => (
          <ProductImageCell src={pickMainImage(record)} count={countImages(record)} label={record.raw_title || ""} />
        ),
      },
      { title: "来源平台", dataIndex: "source_platform", width: 120, render: (v) => v || "-" },
      { title: "采集时间", dataIndex: "created_at", width: 180, render: (v: string) => new Date(v).toLocaleString("zh-CN", { hour12: false }) },
      { title: "原始价格", dataIndex: "raw_price", width: 120, align: "right", render: (v) => (v == null ? "-" : String(v)) },
      { title: "SKU数量", width: 100, align: "right", render: (_, r) => countSkus(r) },
      { title: "图片数量", width: 100, align: "right", render: (_, r) => countImages(r) },
      { title: "采集状态", dataIndex: "status", width: 120, render: (v) => <ProductStatusTag status={v} /> },
      {
        title: "操作",
        key: "actions",
        width: 280,
        render: (_, record) => {
          return (
            <Space>
              <Button
                size="small"
                onClick={() => {
                  setDrawerProduct(record);
                  setDrawerOpen(true);
                }}
              >
                查看
              </Button>
              <Button
                size="small"
                onClick={() => {
                  setPreviewUrls(collectAllImageUrls(record));
                  setPreviewOpen(true);
                }}
              >
                预览图片
              </Button>
              <Button size="small" type="primary" onClick={() => props.onAction({ type: "fine", rawProductId: record.id })}>
                精细化
              </Button>
              <Button size="small" onClick={() => props.onAction({ type: "mutation", rawProductId: record.id })}>
                裂变
              </Button>
              <Dropdown
                menu={{
                  items: [
                    {
                      key: "delete",
                      label: "删除",
                      onClick: async () => {
                        try {
                          await apiClient.deleteRawProduct(record.id);
                          setRows((prev) => prev.filter((item) => item.id !== record.id));
                          message.success("已删除");
                        } catch (error) {
                          message.error(`删除失败：${String(error)}`);
                        }
                      },
                    },
                  ],
                }}
              >
                <Button size="small">更多</Button>
              </Dropdown>
            </Space>
          );
        },
      },
    ],
    [props],
  );

  return (
    <>
      <Space direction="vertical" style={{ width: "100%" }} size={12}>
        <Space style={{ width: "100%", justifyContent: "space-between" }}>
          <Typography.Title level={4} style={{ margin: 0 }}>
            原始数据
          </Typography.Title>
          <Space>
            <Button
              disabled={!selectedRowKeys.length}
              onClick={async () => {
                const ids = selectedRowKeys.map((key) => Number(key));
                setLoading(true);
                try {
                  await Promise.all(ids.map((id) => apiClient.analyzeProduct(id)));
                  message.success("已触发AI识别");
                } catch (error) {
                  message.error(`批量识别失败：${String(error)}`);
                } finally {
                  setLoading(false);
                }
              }}
            >
              批量AI识别
            </Button>
            <Button
              danger
              disabled={!selectedRowKeys.length}
              onClick={async () => {
                const ids = selectedRowKeys.map((key) => Number(key));
                setLoading(true);
                try {
                  await Promise.all(ids.map((id) => apiClient.deleteRawProduct(id)));
                  setRows((prev) => prev.filter((item) => !ids.includes(item.id)));
                  setSelectedRowKeys([]);
                  message.success("已删除所选");
                } catch (error) {
                  message.error(`批量删除失败：${String(error)}`);
                } finally {
                  setLoading(false);
                }
              }}
            >
              批量删除
            </Button>
          </Space>
        </Space>

        <Table
          rowKey="id"
          loading={loading}
          dataSource={rows}
          columns={columns}
          rowSelection={{
            selectedRowKeys,
            onChange: setSelectedRowKeys,
          }}
          pagination={{ pageSize: 20 }}
        />
      </Space>

      <ProductDetailDrawer open={drawerOpen} rawProduct={drawerProduct} onClose={() => setDrawerOpen(false)} />
      <ImagePreviewModal open={previewOpen} title="原始图片预览" urls={previewUrls} onClose={() => setPreviewOpen(false)} />
    </>
  );
}
