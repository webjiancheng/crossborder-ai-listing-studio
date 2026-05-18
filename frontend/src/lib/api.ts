export interface ApiClientOptions {
  baseUrl?: string;
}

export interface RequestOptions {
  userId?: number;
  useOwnApiKey?: boolean;
}

export interface ExportPreviewPayload {
  listing_product_id: number;
  platform: string;
  template_key: string;
  user_id?: number;
}

export interface ExportJobPayload {
  listing_product_id: number;
  platform: string;
  template_key: string;
  user_id?: number;
}

export interface ImageGridResponse {
  id: number;
  listing_product_id: number;
  image_path: string | null;
  prompt: string | null;
  negative_prompt: string | null;
  model_provider: string | null;
  status: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExportPreviewResponse {
  listing_product_id: number;
  platform: string;
  template_key: string;
  product_count: number;
  sku_count: number;
  missing_fields: string[];
  risk_fields: string[];
  export_columns: string[];
  issues: Array<{
    severity: string;
    field_key: string;
    field_label: string;
    source_path: string;
    message: string;
    listing_product_id: number;
    sku_id: number | null;
    sku_code: string | null;
    suggestion: string | null;
  }>;
  sample_row: Record<string, unknown>;
}

export interface FineOperationPreviewResponse {
  raw_product_id: number;
  category_id: string | null;
  precheck: {
    has_product_dna: boolean;
    has_category_id: boolean;
    has_title: boolean;
    has_skus: boolean;
    has_images: boolean;
    has_cost: boolean;
    low_confidence_fields: string[];
  };
  operation_plan: Record<string, unknown>;
  title_candidates: {
    title_cn_candidates: string[];
    title_en_candidates: string[];
    recommended_title_cn: string;
    recommended_title_en: string;
    main_keyword: string;
    seo_keywords: string[];
  };
  sku_preview: Array<{
    sku_code: string;
    spec_name_1: string | null;
    spec_value_1: string | null;
    spec_name_2: string | null;
    spec_value_2: string | null;
    purchase_price: number | null;
    suggested_price: number | null;
    stock: number | null;
  }>;
  description_preview: { description: string };
  image_strategy: Record<string, unknown>;
  estimated_api_cost: number;
  risk_notes: string[];
}

export interface FineOperationResponse {
  listing_product_id: number;
  raw_product_id: number;
  mode: string;
  category_id: string | null;
  title_cn: string | null;
  title_en: string | null;
}

export interface RawProductResponse {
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

export interface ProductImageResponse {
  id: number;
  listing_product_id: number;
  image_type: string | null;
  image_path: string | null;
  source_type: string | null;
  prompt: string | null;
  model_provider: string | null;
  grid_id: number | null;
  grid_position: number | null;
  sort_order: number | null;
  selected: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductAnalysisResponse {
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
    field_evidence: Record<string, { value: unknown; confidence: number; sources: string[] }>;
    manual_review_fields: string[];
    conflicts: Array<{ field: string; values: string[]; sources: string[]; need_manual_review: boolean }>;
  };
  created_at: string;
  updated_at: string;
}

export interface CategoryCandidateResponse {
  category_id: string;
  category_name: string;
  category_path: string;
  confidence: number;
  reason: string;
  matched_keywords: string[];
  risk: string;
}

export interface ExportFieldConfigPageResponse {
  platform: string;
  template_code: string;
  fields: Array<{
    id: number;
    platform: string;
    template_code: string;
    field_key: string;
    field_label: string;
    source_entity: string | null;
    source_path: string | null;
    data_type: string | null;
    required: boolean;
    condition_required: string | null;
    default_value: string | null;
    transform_rule: string | null;
    validator_rule: string | null;
    display_order: number;
    enabled: boolean;
    created_at: string;
    updated_at: string;
  }>;
}

export class ApiClient {
  constructor(private readonly options: ApiClientOptions = {}) {}

  private buildUrl(path: string): string {
    const baseUrl = this.options.baseUrl ?? "";
    return `${baseUrl}${path}`;
  }

  private buildQuery(options?: RequestOptions): string {
    const params = new URLSearchParams();
    if (options?.userId !== undefined) {
      params.set("user_id", String(options.userId));
    }
    if (options?.useOwnApiKey) {
      params.set("use_own_api_key", "true");
    }
    const query = params.toString();
    return query ? `?${query}` : "";
  }

  listProducts(): Promise<Response> {
    return fetch(this.buildUrl("/api/products"));
  }

  listRawProducts(): Promise<Response> {
    return fetch(this.buildUrl("/api/raw-products"));
  }

  deleteRawProduct(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/raw-products/${rawProductId}`), { method: "DELETE" });
  }

  analyzeProduct(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/analyze`), { method: "POST" });
  }

  getProductAnalysis(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/analysis`));
  }

  matchCategory(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/match-category`), { method: "POST" });
  }

  getCategoryCandidates(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/category-candidates`));
  }

  getFineOperationPreview(rawProductId: number, options?: RequestOptions): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/fine-operation/preview${this.buildQuery(options)}`));
  }

  runFineOperation(rawProductId: number, options?: RequestOptions): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/fine-operation${this.buildQuery(options)}`), { method: "POST" });
  }

  createMutationCandidates(rawProductId: number, options?: RequestOptions): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/mutation-candidates${this.buildQuery(options)}`), { method: "POST" });
  }

  listMutationCandidates(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/mutation-candidates`));
  }

  selectMutationCandidate(candidateId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/mutation-candidates/${candidateId}/select`), { method: "POST" });
  }

  generateSelectedMutations(options?: RequestOptions): Promise<Response> {
    return fetch(this.buildUrl(`/api/mutations/generate-selected${this.buildQuery(options)}`), { method: "POST" });
  }

  createImageGrid(listingId: number, options?: RequestOptions): Promise<Response> {
    return fetch(this.buildUrl(`/api/listings/${listingId}/image-grid${this.buildQuery(options)}`), { method: "POST" });
  }

  listListingImages(listingId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/listings/${listingId}/images`));
  }

  listListingSkus(listingId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/listings/${listingId}/skus`));
  }

  generateListingImages(listingId: number, payload: { types: string[]; sku_ids?: number[] }): Promise<Response> {
    return fetch(this.buildUrl(`/api/listings/${listingId}/images/generate`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  }

  previewExport(payload: ExportPreviewPayload): Promise<Response> {
    return fetch(this.buildUrl("/api/export/preview"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  }

  listExportFieldConfigs(platform: string, templateCode: string): Promise<Response> {
    const params = new URLSearchParams({ platform, template_code: templateCode });
    return fetch(this.buildUrl(`/api/export-field-configs?${params.toString()}`));
  }

  createExportJob(payload: ExportJobPayload): Promise<Response> {
    return fetch(this.buildUrl("/api/export/jobs"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  }
}

export const apiClient = new ApiClient();
