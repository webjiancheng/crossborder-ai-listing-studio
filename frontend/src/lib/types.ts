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
  failureReason?: string;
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
