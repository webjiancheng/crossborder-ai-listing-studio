import { Tag } from "antd";

export type ProductStatusKey =
  | "raw"
  | "analyzed"
  | "category_matched"
  | "fine_operated"
  | "mutation_candidate_ready"
  | "mutated"
  | "ready_to_export"
  | "exported"
  | "failed"
  | "unknown";

const STATUS_META: Record<ProductStatusKey, { color: string; label: string }> = {
  raw: { color: "default", label: "未处理" },
  analyzed: { color: "blue", label: "已识别" },
  category_matched: { color: "geekblue", label: "类目已匹配" },
  fine_operated: { color: "green", label: "已精细化" },
  mutation_candidate_ready: { color: "purple", label: "裂变候选就绪" },
  mutated: { color: "magenta", label: "已裂变" },
  ready_to_export: { color: "cyan", label: "可导出" },
  exported: { color: "success", label: "已导出" },
  failed: { color: "error", label: "失败" },
  unknown: { color: "default", label: "未知" },
};

export function ProductStatusTag(props: { status?: string | null }) {
  const key: ProductStatusKey = (props.status as ProductStatusKey) || "unknown";
  const meta = STATUS_META[key] ?? STATUS_META.unknown;
  return <Tag color={meta.color}>{meta.label}</Tag>;
}

