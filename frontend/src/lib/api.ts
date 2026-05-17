import type { ExportHistoryItem } from "./types";

export interface ApiClientOptions {
  baseUrl?: string;
}

export interface ExportPreviewPayload {
  listing_product_id: number;
  platform: string;
  template_key: string;
  user_id?: number;
}

export class ApiClient {
  constructor(private readonly options: ApiClientOptions = {}) {}

  private buildUrl(path: string): string {
    const baseUrl = this.options.baseUrl ?? "";
    return `${baseUrl}${path}`;
  }

  listProducts(): Promise<Response> {
    return fetch(this.buildUrl("/api/products"));
  }

  analyzeProduct(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/analyze`), { method: "POST" });
  }

  matchCategory(rawProductId: number): Promise<Response> {
    return fetch(this.buildUrl(`/api/products/${rawProductId}/match-category`), { method: "POST" });
  }

  getFineOperationPreview(rawProductId: number, userId?: number): Promise<Response> {
    const suffix = userId ? `?user_id=${userId}` : "";
    return fetch(this.buildUrl(`/api/products/${rawProductId}/fine-operation/preview${suffix}`));
  }

  runFineOperation(rawProductId: number, userId?: number): Promise<Response> {
    const suffix = userId ? `?user_id=${userId}` : "";
    return fetch(this.buildUrl(`/api/products/${rawProductId}/fine-operation${suffix}`), { method: "POST" });
  }

  createMutationCandidates(rawProductId: number, userId?: number): Promise<Response> {
    const suffix = userId ? `?user_id=${userId}` : "";
    return fetch(this.buildUrl(`/api/products/${rawProductId}/mutation-candidates${suffix}`), { method: "POST" });
  }

  createImageGrid(listingId: number, userId?: number): Promise<Response> {
    const suffix = userId ? `?user_id=${userId}` : "";
    return fetch(this.buildUrl(`/api/listings/${listingId}/image-grid${suffix}`), { method: "POST" });
  }

  previewExport(payload: ExportPreviewPayload): Promise<Response> {
    return fetch(this.buildUrl("/api/export/preview"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  }

  createExportJob(item: ExportHistoryItem): Promise<Response> {
    return fetch(this.buildUrl("/api/export/jobs"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(item),
    });
  }
}

export const apiClient = new ApiClient();
