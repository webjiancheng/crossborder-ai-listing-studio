import { Button, Divider, Drawer, Space, Typography, message } from "antd";
import { useMemo, useState } from "react";

import { apiClient } from "../../lib/api";
import { ProductImageCell } from "./ProductImageCell";
import { ImageTypeSelector, type ImageTypeKey } from "./ImageTypeSelector";
import { PromptPreviewBox } from "./PromptPreviewBox";
import { ImagePreviewModal } from "./ImagePreviewModal";

function buildStorageUrl(path?: string | null): string {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  return path.startsWith("/") ? path : `/${path}`;
}

export function ImageGenerationDrawer(props: {
  open: boolean;
  listingProductId: number | null;
  productTitle?: string;
  fourGridPrompt?: string;
  skuPrompts?: string[];
  sizePrompt?: string;
  onClose: () => void;
  onGenerated?: (payload: { fourGridImagePath?: string | null }) => void;
}) {
  const [selectedTypes, setSelectedTypes] = useState<ImageTypeKey[]>([]);
  const [loading, setLoading] = useState(false);
  const [fourGridImagePath, setFourGridImagePath] = useState<string | null>(null);
  const [generatedUrls, setGeneratedUrls] = useState<string[]>([]);
  const [previewOpen, setPreviewOpen] = useState(false);

  const promptPreview = useMemo(() => {
    const blocks: string[] = [];
    if (selectedTypes.includes("four_grid")) {
      blocks.push(`【四宫格】\n${props.fourGridPrompt || "-"}`);
    }
    if (selectedTypes.includes("sku")) {
      blocks.push(`【SKU图】\n${(props.skuPrompts || []).slice(0, 6).join("\n") || "-"}`);
    }
    if (selectedTypes.includes("size")) {
      blocks.push(`【尺寸图】\n${props.sizePrompt || "-"}`);
    }
    if (selectedTypes.some((t) => ["main", "carousel", "detail", "package"].includes(t))) {
      blocks.push("【其他类型】\n第一版先统一从表格触发生成面板，后续接入具体生图/本地叠加与用途写回。");
    }
    return blocks.join("\n\n");
  }, [selectedTypes, props.fourGridPrompt, props.skuPrompts, props.sizePrompt]);

  return (
    <Drawer
      open={props.open}
      onClose={props.onClose}
      title="AI生成图片（表格触发）"
      width={720}
      destroyOnClose
    >
      <Space direction="vertical" style={{ width: "100%" }} size={12}>
        <Typography.Text type="secondary">
          商品：{props.productTitle || "-"} / Listing #{props.listingProductId ?? "-"}
        </Typography.Text>

        <ImageTypeSelector value={selectedTypes} onChange={setSelectedTypes} />

        <PromptPreviewBox value={promptPreview || "请选择要生成的图片类型"} />

        <Divider />

        <Space>
          <Button
            type="primary"
            disabled={!selectedTypes.length || !props.listingProductId}
            loading={loading}
            onClick={async () => {
              if (!props.listingProductId) return;
              setLoading(true);
              try {
                let generatedFourGridPath: string | null | undefined;
                const nonGridTypes = selectedTypes.filter((t) => t !== "four_grid");
                if (nonGridTypes.length) {
                  const resp = await apiClient.generateListingImages(props.listingProductId, { types: nonGridTypes });
                  const data = (await resp.json()) as Array<{ image_path?: string | null }>;
                  const urls = data
                    .map((item) => item.image_path)
                    .filter((v): v is string => Boolean(v))
                    .map((p) => buildStorageUrl(p));
                  setGeneratedUrls(urls);
                  message.success(`已生成图片：${urls.length}`);
                }

                if (selectedTypes.includes("four_grid")) {
                  const resp = await apiClient.createImageGrid(props.listingProductId);
                  const data = (await resp.json()) as { image_path?: string | null };
                  generatedFourGridPath = data.image_path ?? null;
                  setFourGridImagePath(generatedFourGridPath);
                  message.success("已生成四宫格（Mock占位图）");
                }
                props.onGenerated?.({ fourGridImagePath: generatedFourGridPath });
              } catch (error) {
                message.error(`生成失败：${String(error)}`);
              } finally {
                setLoading(false);
              }
            }}
          >
            生成
          </Button>
          <Button onClick={props.onClose}>关闭</Button>
        </Space>

        {fourGridImagePath ? (
          <div>
            <Typography.Text type="secondary">生成结果</Typography.Text>
            <div style={{ marginTop: 8 }}>
              <ProductImageCell src={buildStorageUrl(fourGridImagePath)} count={4} label="四宫格" size={96} />
            </div>
          </div>
        ) : null}

        {generatedUrls.length ? (
          <div>
            <Typography.Text type="secondary">生成结果（可预览）</Typography.Text>
            <div style={{ marginTop: 8, display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
              {generatedUrls.slice(0, 9).map((url) => (
                <ProductImageCell key={url} src={url} count={1} size={96} />
              ))}
            </div>
            <div style={{ marginTop: 8 }}>
              <Button size="small" onClick={() => setPreviewOpen(true)}>
                预览全部（{generatedUrls.length}）
              </Button>
            </div>
          </div>
        ) : null}
      </Space>

      <ImagePreviewModal open={previewOpen} title="生成图片预览" urls={generatedUrls} onClose={() => setPreviewOpen(false)} />
    </Drawer>
  );
}
