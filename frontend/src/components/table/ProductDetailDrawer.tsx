import { Descriptions, Divider, Drawer, Space, Typography } from "antd";

import type { RawProductResponse } from "../../lib/api";
import { ImagePreviewModal } from "./ImagePreviewModal";
import { useMemo, useState } from "react";

function parseJson<T>(value: string | null | undefined): T | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

function buildStorageUrl(path?: string | null): string {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  return path.startsWith("/") ? path : `/${path}`;
}

export function ProductDetailDrawer(props: {
  open: boolean;
  rawProduct: RawProductResponse | null;
  onClose: () => void;
}) {
  const [previewOpen, setPreviewOpen] = useState(false);
  const images = useMemo(() => {
    const rawImages = parseJson<string[]>(props.rawProduct?.raw_images_json) ?? [];
    const attributes = parseJson<{
      main_images?: string[];
      carousel_images?: string[];
      sku_images?: string[];
      detail_images?: string[];
      size_chart_images?: string[];
    }>(props.rawProduct?.raw_attributes_json);
    const merged = [
      ...(attributes?.main_images ?? []),
      ...(attributes?.carousel_images ?? []),
      ...(attributes?.sku_images ?? []),
      ...(attributes?.detail_images ?? []),
      ...(attributes?.size_chart_images ?? []),
      ...rawImages,
    ];
    const uniq = Array.from(new Set(merged.filter(Boolean)));
    return uniq.map((item) => buildStorageUrl(item));
  }, [props.rawProduct]);

  return (
    <>
      <Drawer
        open={props.open}
        onClose={props.onClose}
        title="采集详情"
        width={720}
        destroyOnClose
      >
        {props.rawProduct ? (
          <>
            <Typography.Title level={5} style={{ marginTop: 0 }}>
              原始信息
            </Typography.Title>
            <Descriptions column={1} size="small">
              <Descriptions.Item label="原始标题">{props.rawProduct.raw_title || "-"}</Descriptions.Item>
              <Descriptions.Item label="来源平台">{props.rawProduct.source_platform || "-"}</Descriptions.Item>
              <Descriptions.Item label="来源链接">
                {props.rawProduct.source_url ? (
                  <a href={props.rawProduct.source_url} target="_blank" rel="noreferrer">
                    打开
                  </a>
                ) : (
                  "-"
                )}
              </Descriptions.Item>
              <Descriptions.Item label="采集时间">{new Date(props.rawProduct.created_at).toLocaleString("zh-CN", { hour12: false })}</Descriptions.Item>
              <Descriptions.Item label="状态">{props.rawProduct.status || "-"}</Descriptions.Item>
            </Descriptions>
            <Divider />
            <Space direction="vertical" style={{ width: "100%" }}>
              <Typography.Title level={5} style={{ margin: 0 }}>
                原始图片
              </Typography.Title>
              <a onClick={() => setPreviewOpen(true)}>预览（{images.length}）</a>
              {props.rawProduct.page_screenshot_path ? (
                <div>
                  <Typography.Text type="secondary">页面截图：</Typography.Text>{" "}
                  <a href={buildStorageUrl(props.rawProduct.page_screenshot_path)} target="_blank" rel="noreferrer">
                    打开
                  </a>
                </div>
              ) : null}
            </Space>
            <Divider />
            <Typography.Title level={5} style={{ marginTop: 0 }}>
              原始描述
            </Typography.Title>
            <Typography.Paragraph style={{ whiteSpace: "pre-wrap" }}>
              {props.rawProduct.raw_description || "-"}
            </Typography.Paragraph>
          </>
        ) : (
          <Typography.Text type="secondary">未选择商品</Typography.Text>
        )}
      </Drawer>
      <ImagePreviewModal open={previewOpen} title="原始图片" urls={images} onClose={() => setPreviewOpen(false)} />
    </>
  );
}

