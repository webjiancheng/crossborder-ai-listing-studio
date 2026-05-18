import { Checkbox, Space, Typography } from "antd";

export type ImageTypeKey = "main" | "carousel" | "sku" | "detail" | "size" | "package" | "four_grid";

const OPTIONS: Array<{ value: ImageTypeKey; label: string; costHint: string }> = [
  { value: "main", label: "主图", costHint: "生图1次" },
  { value: "carousel", label: "轮播图", costHint: "生图1次/张" },
  { value: "sku", label: "SKU图", costHint: "每个SKU生图1次" },
  { value: "detail", label: "详情图", costHint: "生图1次/张" },
  { value: "size", label: "尺寸图", costHint: "生图1次（底图）+ 本地叠加标注" },
  { value: "package", label: "包装清单图", costHint: "生图1次" },
  { value: "four_grid", label: "四宫格", costHint: "生图1次，可切4张" },
];

export function ImageTypeSelector(props: {
  value: ImageTypeKey[];
  onChange: (next: ImageTypeKey[]) => void;
}) {
  return (
    <Space direction="vertical" style={{ width: "100%" }} size={6}>
      <Checkbox.Group
        value={props.value}
        options={OPTIONS.map((opt) => ({ value: opt.value, label: opt.label }))}
        onChange={(next) => props.onChange(next as ImageTypeKey[])}
      />
      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
        预计消耗：{OPTIONS.filter((opt) => props.value.includes(opt.value)).map((opt) => `${opt.label}(${opt.costHint})`).join("，") || "-"}
      </Typography.Text>
    </Space>
  );
}
