export type WorkflowStatus =
  | "raw"
  | "analyzed"
  | "category_matched"
  | "fine_operated"
  | "mutation_candidate_ready"
  | "mutated"
  | "ready_to_export"
  | "exported"
  | "failed";

export type StatusFilter = WorkflowStatus | "all";

export interface WorkflowProduct {
  id: number;
  platform: string;
  title: string;
  screenshot: string;
  skuCount: string;
  status: WorkflowStatus;
  sourceUrl?: string;
  collector?: string;
  platformSku?: string;
  sourceId?: string;
  categoryPath?: string;
  shopName?: string;
  attributesText?: string;
  skuText?: string;
  stock?: string;
  currency?: string;
  originalPrice?: string;
  rawPrice?: string;
  videoUrl?: string;
  mainImage?: string;
  mainImageCount?: number;
  detailImageCount?: number;
  createdAt?: string;
  failureReason?: string;
}

export interface RawProductDto {
  id: number;
  source_platform: string | null;
  source_url: string | null;
  raw_title: string | null;
  raw_price: number | null;
  raw_images_json: string | null;
  raw_skus_json: string | null;
  raw_description: string | null;
  raw_attributes_json: string | null;
  page_screenshot_path: string | null;
  status: string | null;
  created_at: string;
  updated_at: string;
}

export interface WorkflowActionLog {
  title: string;
  detail: string;
}

export interface ExportHistoryItem {
  platform: string;
  template: string;
  batch: string;
  status: string;
}

export interface AnalysisFieldEvidenceDto {
  value: unknown;
  confidence: number;
  sources: string[];
}

export interface ProductAnalysisDto {
  id: number;
  raw_product_id: number;
  product_dna: {
    product_identity: {
      product_name: string;
      product_type: string;
      main_usage: string;
    };
    material: string[];
    functions: string[];
    scenes: string[];
    target_users: string[];
    category_keywords: string[];
    risk_flags: string[];
    field_evidence: Record<string, AnalysisFieldEvidenceDto>;
    manual_review_fields: string[];
    conflicts: Array<{
      field: string;
      values: string[];
      sources: string[];
      need_manual_review: boolean;
    }>;
  };
  created_at: string;
  updated_at: string;
}

export interface CategoryCandidateDto {
  category_id: string;
  category_name: string;
  category_path: string;
  confidence: number;
  reason: string;
  matched_keywords: string[];
  risk: string;
}
