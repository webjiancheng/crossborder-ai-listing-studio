import { useEffect, useMemo, useState } from "react";

import { apiClient, type CategoryCandidateResponse, type ProductAnalysisResponse } from "./lib/api";
import { createTranslator, localizeData, type Locale } from "./lib/i18n";
import type {
  CategoryCandidateDto,
  ExportHistoryItem,
  ProductAnalysisDto,
  RawProductDto,
  StatusFilter,
  WorkflowActionLog,
  WorkflowProduct,
  WorkflowStatus,
} from "./lib/types";
import { dashboardMockData, type WorkspaceKey } from "./stores";

type DashboardData = typeof dashboardMockData;
type Translate = ReturnType<typeof createTranslator>;

const localeStorageKey = "listing-studio-locale";

const navigationItems: Array<{ key: WorkspaceKey; label: string; kicker: string }> = [
  { key: "workspace", label: "Workspace", kicker: "Overview" },
  { key: "rawInbox", label: "Raw Inbox", kicker: "Collected" },
  { key: "productDetail", label: "Product Detail", kicker: "Evidence" },
  { key: "fineOperation", label: "Fine Operation", kicker: "Polish" },
  { key: "lightMutation", label: "Light Mutation", kicker: "Variants" },
  { key: "fourGrid", label: "Four Grid", kicker: "Image Lab" },
  { key: "exportCenter", label: "Export Center", kicker: "Exports" },
  { key: "exportFieldConfig", label: "Export Field Config", kicker: "Mapping" },
  { key: "categoryLibrary", label: "Category Library", kicker: "Tree" },
  { key: "packageItems", label: "Package Items", kicker: "VID" },
  { key: "modelSettings", label: "Model Settings", kicker: "Models" },
  { key: "promptSettings", label: "Prompt Settings", kicker: "Prompts" },
  { key: "membership", label: "Membership", kicker: "Plan" },
];

const statusOptions: StatusFilter[] = [
  "all",
  "raw",
  "analyzed",
  "category_matched",
  "fine_operated",
  "mutation_candidate_ready",
  "mutated",
  "ready_to_export",
  "exported",
  "failed",
];

function getInitialLocale(): Locale {
  if (typeof window === "undefined") {
    return "zh-CN";
  }

  const savedLocale = window.localStorage.getItem(localeStorageKey);
  return savedLocale === "en" ? "en" : "zh-CN";
}

function MetricCard(props: { label: string; value: string; detail: string }) {
  return (
    <article className="metric-card">
      <span>{props.label}</span>
      <strong>{props.value}</strong>
      <p>{props.detail}</p>
    </article>
  );
}

function SectionCard(props: {
  title: string;
  eyebrow?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`section-card ${props.className ?? ""}`.trim()}>
      {props.eyebrow ? <span className="section-eyebrow">{props.eyebrow}</span> : null}
      <h3>{props.title}</h3>
      {props.children}
    </section>
  );
}

function ActionButton(props: {
  label: string;
  onClick: () => void;
  tone?: "primary" | "secondary";
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      className={`action-button ${props.tone === "secondary" ? "secondary" : "primary"}`}
      onClick={props.onClick}
      disabled={props.disabled}
    >
      {props.label}
    </button>
  );
}

function parseJson<T>(value: string | null | undefined): T | null {
  if (!value) {
    return null;
  }

  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

function formatMoney(value?: string, currency?: string): string {
  if (!value) {
    return "-";
  }
  return currency ? `${currency} ${value}` : value;
}

function formatDateTime(value?: string): string {
  if (!value) {
    return "-";
  }
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("zh-CN", { hour12: false });
}

function buildStorageUrl(path?: string): string {
  if (!path || path === "-" || /^https?:\/\//.test(path)) {
    return path || "";
  }
  return path.startsWith("/") ? path : `/${path}`;
}

function normalizeWorkflowStatus(value: string | null | undefined): WorkflowStatus {
  switch (value) {
    case "analyzed":
    case "category_matched":
    case "fine_operated":
    case "mutation_candidate_ready":
    case "mutated":
    case "ready_to_export":
    case "exported":
    case "failed":
      return value;
    default:
      return "raw";
  }
}

function mapRawProductToWorkflowProduct(item: RawProductDto): WorkflowProduct {
  const skuPayload = parseJson<{ sku_images?: string[]; sku_text?: string }>(item.raw_skus_json);
  const attributePayload = parseJson<{
    sku_images?: string[];
    error_message?: string;
    source_id?: string;
    platform_sku?: string;
    category_path?: string;
    shop_name?: string;
    attributes_text?: string;
    sku_text?: string;
    stock?: string;
    main_image?: string;
    main_images?: string[];
    detail_images?: string[];
    video_url?: string;
    collector?: string;
    currency?: string;
    original_price?: string | number;
  }>(item.raw_attributes_json);
  const skuImageCount = skuPayload?.sku_images?.length ?? attributePayload?.sku_images?.length ?? 0;
  const rawPrice = item.raw_price != null ? String(item.raw_price) : "";
  const screenshot = item.page_screenshot_path || "-";

  return {
    id: item.id,
    platform: item.source_platform || "-",
    title: item.raw_title || "Untitled product",
    screenshot,
    skuCount: String(skuImageCount),
    status: normalizeWorkflowStatus(item.status),
    sourceUrl: item.source_url || "",
    collector: attributePayload?.collector || "",
    platformSku: attributePayload?.platform_sku || "",
    sourceId: attributePayload?.source_id || "",
    categoryPath: attributePayload?.category_path || "",
    shopName: attributePayload?.shop_name || "",
    attributesText: item.raw_description || attributePayload?.attributes_text || "",
    skuText: skuPayload?.sku_text || attributePayload?.sku_text || "",
    stock: attributePayload?.stock || "",
    currency: attributePayload?.currency || "",
    originalPrice: attributePayload?.original_price != null ? String(attributePayload.original_price) : "",
    rawPrice,
    videoUrl: attributePayload?.video_url || "",
    mainImage: attributePayload?.main_image || attributePayload?.main_images?.[0] || "",
    mainImageCount: attributePayload?.main_images?.length || 0,
    detailImageCount: attributePayload?.detail_images?.length || 0,
    createdAt: item.created_at,
    failureReason: attributePayload?.error_message,
  };
}

function WorkspaceView(props: {
  dashboardData: DashboardData;
  selectedProduct: WorkflowProduct;
  workflowItems: WorkflowProduct[];
  onQuickOpen: (page: WorkspaceKey) => void;
  statusLabels: Record<StatusFilter, string>;
  t: Translate;
}) {
  const { workspace } = props.dashboardData;
  const statusCounts = useMemo(() => {
    return props.workflowItems.reduce<Record<WorkflowStatus, number>>(
      (acc, item) => {
        acc[item.status] += 1;
        return acc;
      },
      {
        raw: 0,
        analyzed: 0,
        category_matched: 0,
        fine_operated: 0,
        mutation_candidate_ready: 0,
        mutated: 0,
        ready_to_export: 0,
        exported: 0,
        failed: 0,
      },
    );
  }, [props.workflowItems]);

  return (
    <div className="page-grid">
      <div className="metric-grid">
        {workspace.metrics.map((metric) => (
          <MetricCard key={metric.label} {...metric} />
        ))}
      </div>
      <SectionCard title={props.t("Workflow Queue")} eyebrow={props.t("Today")}>
        <div className="tag-grid">
          {workspace.workQueue.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.status === "failed" ? statusCounts.failed : item.count}</strong>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Daily Pipeline")} eyebrow={props.t("Pipeline Pulse")}>
        <div className="timeline-list">
          {workspace.timeline.map((item) => (
            <div key={item.stage} className="timeline-item">
              <div>
                <strong>{item.stage}</strong>
                <p>{item.detail}</p>
              </div>
              <span>{item.count}</span>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Quota Snapshot")} eyebrow={props.t("Membership")}>
        <div className="metric-grid">
          {workspace.quota.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Workflow Shortcuts")} eyebrow={props.t("Current Product")}>
        <div className="action-row">
          <ActionButton label={props.t("Open Raw Inbox")} onClick={() => props.onQuickOpen("rawInbox")} />
          <ActionButton label={props.t("Review Product Detail")} onClick={() => props.onQuickOpen("productDetail")} tone="secondary" />
          <ActionButton label={props.t("Go To Export Center")} onClick={() => props.onQuickOpen("exportCenter")} tone="secondary" />
        </div>
        <div className="preview-card">
          <strong>{props.selectedProduct.title}</strong>
          <p>
            {props.t("Current workflow status:")} {props.statusLabels[props.selectedProduct.status]}
          </p>
          <p>
            {props.t("API path hint:")} {apiClient.constructor.name === "ApiClient" ? "/api/products/{id}/fine-operation/preview" : "-"}
          </p>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Watchlist")} eyebrow={props.t("Pending")}>
        <div className="pill-list">
          {workspace.watchlist.map((item) => (
            <span key={item} className="soft-pill">
              {item}
            </span>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}

function RawInboxView(props: {
  workflowItems: WorkflowProduct[];
  selectedIds: number[];
  statusFilter: StatusFilter;
  onToggleSelect: (id: number) => void;
  onFilterChange: (value: StatusFilter) => void;
  onOpenProduct: (id: number) => void;
  onBatchAnalyze: () => void;
  onBatchFineOperation: () => void;
  onBatchMutation: () => void;
  onDeleteSelected: () => void;
  onDeleteProduct: (id: number) => void;
  statusLabels: Record<StatusFilter, string>;
  t: Translate;
}) {
  const filteredItems =
    props.statusFilter === "all"
      ? props.workflowItems
      : props.workflowItems.filter((item) => item.status === props.statusFilter);

  return (
    <div className="page-grid">
      <SectionCard title={props.t("Collector Toolbar")} eyebrow={props.t("Batch Actions")}>
        <div className="toolbar-row">
          <div className="filter-row">
            {statusOptions.map((item) => (
              <button
                key={item}
                type="button"
                className={item === props.statusFilter ? "filter-chip active" : "filter-chip"}
                onClick={() => props.onFilterChange(item)}
              >
                {props.statusLabels[item]}
              </button>
            ))}
          </div>
          <div className="action-row">
            <ActionButton label={props.t("Batch Analyze")} onClick={props.onBatchAnalyze} />
            <ActionButton label={props.t("Batch Fine Operation")} onClick={props.onBatchFineOperation} tone="secondary" />
            <ActionButton label={props.t("Batch Light Mutation")} onClick={props.onBatchMutation} tone="secondary" />
            <ActionButton label={props.t("Delete Selected")} onClick={props.onDeleteSelected} tone="secondary" disabled={!props.selectedIds.length} />
          </div>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Collected Raw Products")} eyebrow={props.t("Collector Table")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Select")}</th>
                <th>{props.t("Preview")}</th>
                <th>{props.t("Source")}</th>
                <th>{props.t("Title")}</th>
                <th>{props.t("Collector")}</th>
                <th>{props.t("Platform SKU")}</th>
                <th>{props.t("Category Path")}</th>
                <th>{props.t("Price")}</th>
                <th>{props.t("Screenshot")}</th>
                <th>{props.t("SKU")}</th>
                <th>{props.t("Status")}</th>
                <th>{props.t("Failure Reason")}</th>
                <th>{props.t("Open")}</th>
                <th>{props.t("Delete")}</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.length ? (
                filteredItems.map((row) => (
                  <tr key={row.id}>
                    <td>
                      <input type="checkbox" checked={props.selectedIds.includes(row.id)} onChange={() => props.onToggleSelect(row.id)} />
                    </td>
                    <td>
                      {row.mainImage ? <img className="thumb-image" src={row.mainImage} alt={row.title} /> : <span className="muted-text">-</span>}
                    </td>
                    <td>
                      <div className="cell-stack">
                        <strong>{row.platform}</strong>
                        {row.sourceUrl ? (
                          <a className="table-link" href={row.sourceUrl} target="_blank" rel="noreferrer">
                            {props.t("Open Source")}
                          </a>
                        ) : (
                          <span className="muted-text">-</span>
                        )}
                      </div>
                    </td>
                    <td>
                      <div className="cell-stack">
                        <strong>{row.title}</strong>
                        <span className="muted-text">{row.shopName || "-"}</span>
                      </div>
                    </td>
                    <td>{row.collector || "-"}</td>
                    <td>
                      <div className="cell-stack">
                        <strong>{row.platformSku || "-"}</strong>
                        <span className="muted-text">{row.sourceId || "-"}</span>
                      </div>
                    </td>
                    <td className="cell-wrap">{row.categoryPath || "-"}</td>
                    <td>
                      <div className="cell-stack">
                        <strong>{formatMoney(row.rawPrice, row.currency)}</strong>
                        <span className="muted-text">{props.t("Original Price")}: {formatMoney(row.originalPrice, row.currency)}</span>
                      </div>
                    </td>
                    <td>
                      <div className="cell-stack">
                        {row.screenshot && row.screenshot !== "-" ? (
                          <a className="table-link" href={buildStorageUrl(row.screenshot)} target="_blank" rel="noreferrer">
                            {props.t("View Screenshot")}
                          </a>
                        ) : (
                          <span className="muted-text">-</span>
                        )}
                        <span className="muted-text">{formatDateTime(row.createdAt)}</span>
                      </div>
                    </td>
                    <td>{row.skuCount}</td>
                    <td>
                      <span className="status-chip">{props.statusLabels[row.status]}</span>
                    </td>
                    <td>{row.failureReason ?? "-"}</td>
                    <td>
                      <ActionButton label={props.t("Open")} tone="secondary" onClick={() => props.onOpenProduct(row.id)} />
                    </td>
                    <td>
                      <ActionButton label={props.t("Delete")} tone="secondary" onClick={() => props.onDeleteProduct(row.id)} />
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={13}>{props.t("No raw products yet")}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}

function ProductDetailView(props: {
  dashboardData: DashboardData;
  selectedProduct: WorkflowProduct;
  analysisData: ProductAnalysisDto | null;
  categoryCandidates: CategoryCandidateDto[];
  detailFallbackUsed: boolean;
  onNextStep: (page: WorkspaceKey) => void;
  statusLabels: Record<StatusFilter, string>;
  t: Translate;
}) {
  const { productDetail } = props.dashboardData;
  const generatedItems = props.analysisData
    ? [
        { label: "AI title", value: props.analysisData.product_dna.product_identity.product_name || "-" },
        { label: "Category", value: props.selectedProduct.categoryPath || "-" },
        { label: "Selling points", value: props.analysisData.product_dna.functions.join(", ") || "-" },
      ]
    : productDetail.generated;
  const fieldEvidenceItems = props.analysisData
    ? Object.entries(props.analysisData.product_dna.field_evidence).map(([field, evidence]) => ({
        field,
        confidence: evidence.confidence.toFixed(2),
        sources: evidence.sources.join(", "),
      }))
    : productDetail.fieldEvidence;
  const categoryCandidateItems = props.categoryCandidates.length
    ? props.categoryCandidates.map((item) => ({
        categoryPath: item.category_path,
        score: String(item.confidence),
        keywords: item.matched_keywords.join(", ") || "-",
        reason: item.reason || item.risk || "-",
      }))
    : productDetail.categoryCandidates;
  const validationItems = props.analysisData
    ? [
        { label: "Manual Review Fields", value: props.analysisData.product_dna.manual_review_fields.join(", ") || "pass" },
        { label: "Risk Flags", value: props.analysisData.product_dna.risk_flags.join(", ") || "pass" },
        { label: "Source URL", value: props.selectedProduct.sourceUrl ? "pass" : "warning" },
        { label: "Category Path", value: props.selectedProduct.categoryPath ? "pass" : "warning" },
      ]
    : productDetail.validationResults;
  const usageEstimateItems = props.analysisData
    ? [
        { label: "Text AI", value: "1 call", detail: props.analysisData.created_at ? `analysis ${formatDateTime(props.analysisData.created_at)}` : "analysis" },
        { label: "Image AI", value: props.selectedProduct.mainImageCount ? "1 call" : "0 call", detail: "raw evidence only" },
        { label: "Mutation Cost", value: props.categoryCandidates.length ? "1 step ready" : "pending", detail: "category and analysis linked" },
      ]
    : productDetail.usageEstimate;
  return (
    <div className="detail-layout">
      <SectionCard title={props.t("Raw Evidence")} eyebrow={props.t("Left Rail")}>
        <div className="preview-card">
          <strong>{props.selectedProduct.title}</strong>
          <p>
            {props.t("Status")}: {props.statusLabels[props.selectedProduct.status]}
          </p>
          <p>
            {props.t("Screenshot")}: {props.selectedProduct.screenshot}
          </p>
        </div>
        <ul className="detail-list">
          <li>
            <span>{props.t("Source URL")}</span>
            <strong>{props.selectedProduct.sourceUrl || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Collector")}</span>
            <strong>{props.selectedProduct.collector || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Platform SKU")}</span>
            <strong>{props.selectedProduct.platformSku || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Category Path")}</span>
            <strong>{props.selectedProduct.categoryPath || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Shop Name")}</span>
            <strong>{props.selectedProduct.shopName || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Price")}</span>
            <strong>{formatMoney(props.selectedProduct.rawPrice, props.selectedProduct.currency)}</strong>
          </li>
          <li>
            <span>{props.t("Original Price")}</span>
            <strong>{formatMoney(props.selectedProduct.originalPrice, props.selectedProduct.currency)}</strong>
          </li>
          <li>
            <span>{props.t("Stock")}</span>
            <strong>{props.selectedProduct.stock || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Attributes")}</span>
            <strong>{props.selectedProduct.attributesText || "-"}</strong>
          </li>
          <li>
            <span>{props.t("SKU Text")}</span>
            <strong>{props.selectedProduct.skuText || "-"}</strong>
          </li>
          <li>
            <span>{props.t("Image Summary")}</span>
            <strong>
              {props.selectedProduct.mainImageCount || 0} main / {props.selectedProduct.skuCount} sku / {props.selectedProduct.detailImageCount || 0} detail
            </strong>
          </li>
          <li>
            <span>{props.t("Video")}</span>
            <strong>{props.selectedProduct.videoUrl || "-"}</strong>
          </li>
        </ul>
        {props.selectedProduct.mainImage ? (
          <div className="evidence-media">
            <img className="detail-thumb" src={props.selectedProduct.mainImage} alt={props.selectedProduct.title} />
          </div>
        ) : null}
      </SectionCard>
      <SectionCard title={props.t("AI Fields and Category Match")} eyebrow={props.t("Center Panel")}>
        {props.detailFallbackUsed ? <p className="muted-text">{props.t("Detail page is showing fallback mock data for incomplete sections.")}</p> : null}
        <ul className="detail-list">
          {generatedItems.map((item) => (
            <li key={item.label}>
              <span>{props.t(item.label)}</span>
              <strong>{item.value}</strong>
            </li>
          ))}
        </ul>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Field")}</th>
                <th>{props.t("Confidence")}</th>
                <th>{props.t("Sources")}</th>
              </tr>
            </thead>
            <tbody>
              {fieldEvidenceItems.map((item) => (
                <tr key={item.field}>
                  <td>{item.field}</td>
                  <td>{item.confidence}</td>
                  <td>{item.sources}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Candidate Category")}</th>
                <th>{props.t("Score")}</th>
                <th>{props.t("Matched Keywords")}</th>
                <th>{props.t("Reason")}</th>
              </tr>
            </thead>
            <tbody>
              {categoryCandidateItems.map((item) => (
                <tr key={item.categoryPath}>
                  <td>{item.categoryPath}</td>
                  <td>{item.score}</td>
                  <td>{item.keywords}</td>
                  <td>{item.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Validation and Usage Estimate")} eyebrow={props.t("Right Rail")}>
        <div className="preview-stack">
          {productDetail.previews.map((item) => (
            <div key={item.title} className="preview-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
            </div>
          ))}
        </div>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Validation")}</th>
                <th>{props.t("Result")}</th>
              </tr>
            </thead>
            <tbody>
              {validationItems.map((item) => (
                <tr key={item.label}>
                  <td>{props.t(item.label)}</td>
                  <td>{item.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="metric-grid">
          {usageEstimateItems.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
        <div className="action-row">
          <ActionButton label={props.t("Open Fine Operation")} onClick={() => props.onNextStep("fineOperation")} />
          <ActionButton label={props.t("Open Four Grid")} onClick={() => props.onNextStep("fourGrid")} tone="secondary" />
        </div>
      </SectionCard>
    </div>
  );
}

function FineOperationView(props: {
  dashboardData: DashboardData;
  onAddToListingPool: () => void;
  onOpenFourGrid: () => void;
  t: Translate;
}) {
  const { fineOperationPlan, fineOperation } = props.dashboardData;
  return (
    <div className="page-grid">
      <SectionCard title={props.t("Operation Plan")} eyebrow={props.t("Precheck and Actions")}>
        <div className="tag-grid">
          {fineOperationPlan.precheck.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
        <div className="tag-grid">
          {fineOperationPlan.operation.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Choose Titles and SKU Plan")} eyebrow={props.t("Review")}>
        <div className="pill-list">
          {fineOperationPlan.titleCandidates.map((item) => (
            <span key={item} className="soft-pill">
              {item}
            </span>
          ))}
        </div>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("SKU Code")}</th>
                <th>{props.t("Spec")}</th>
                <th>{props.t("Color")}</th>
                <th>{props.t("Suggested")}</th>
              </tr>
            </thead>
            <tbody>
              {fineOperationPlan.skuPreview.map((item) => (
                <tr key={item.skuCode}>
                  <td>{item.skuCode}</td>
                  <td>{item.spec}</td>
                  <td>{item.color}</td>
                  <td>{item.suggested}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Checklist")} eyebrow={props.t("Release Gate")}>
        <div className="preview-stack">
          {fineOperationPlan.reviewChecklist.map((item) => (
            <div key={item} className="preview-card">
              <p>{item}</p>
            </div>
          ))}
        </div>
        <div className="action-row">
          <ActionButton label={props.t("Generate Four Grid")} onClick={props.onOpenFourGrid} />
          <ActionButton label={props.t("Add To Listing Pool")} onClick={props.onAddToListingPool} tone="secondary" />
        </div>
      </SectionCard>
      <div className="page-grid two-column">
        {fineOperation.map((item) => (
          <SectionCard key={item.title} title={item.title} eyebrow={item.eyebrow}>
            <p>{item.detail}</p>
          </SectionCard>
        ))}
      </div>
    </div>
  );
}

function LightMutationView(props: {
  dashboardData: DashboardData;
  onGenerateMutations: () => void;
  onOpenExport: () => void;
  t: Translate;
}) {
  const { lightMutation } = props.dashboardData;
  return (
    <div className="page-grid">
      <SectionCard title={props.t("Mutation Setup")} eyebrow={props.t("Setup")}>
        <div className="tag-grid">
          {lightMutation.settings.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
        <div className="tag-grid">
          {lightMutation.costSummary.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Candidate List")} eyebrow={props.t("Select Variants")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Candidate")}</th>
                <th>{props.t("Changed Fields")}</th>
                <th>{props.t("Needs Image")}</th>
                <th>{props.t("Estimated API")}</th>
                <th>{props.t("Reuse Strategy")}</th>
                <th>{props.t("Status")}</th>
              </tr>
            </thead>
            <tbody>
              {lightMutation.candidates.map((row) => (
                <tr key={row.title}>
                  <td>{row.title}</td>
                  <td>{row.changedFields}</td>
                  <td>{row.needsImage}</td>
                  <td>{row.apiCost}</td>
                  <td>{row.reuse}</td>
                  <td>{row.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="action-row">
          <ActionButton label={props.t("Generate Selected Mutations")} onClick={props.onGenerateMutations} />
          <ActionButton label={props.t("Open Export Center")} onClick={props.onOpenExport} tone="secondary" />
        </div>
      </SectionCard>
      <SectionCard title={props.t("Image Assignment")} eyebrow={props.t("Four-grid Routing")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Variant")}</th>
                <th>{props.t("Image Slot")}</th>
                <th>{props.t("Source")}</th>
              </tr>
            </thead>
            <tbody>
              {lightMutation.imageAssignments.map((item) => (
                <tr key={item.variant}>
                  <td>{item.variant}</td>
                  <td>{item.imageSlot}</td>
                  <td>{item.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Generated Results")} eyebrow={props.t("Output")}>
        <div className="preview-stack">
          {lightMutation.outputs.map((item) => (
            <div key={item.title} className="preview-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}

function FourGridView(props: {
  dashboardData: DashboardData;
  onPushToExport: () => void;
  t: Translate;
}) {
  const { fourGridPlan, fourGrid } = props.dashboardData;
  return (
    <div className="page-grid">
      <SectionCard title={props.t("Image Strategy")} eyebrow={props.t("Grid Plan")}>
        <div className="tag-grid">
          <div className="tag-panel">
            <span>{props.t("Mode")}</span>
            <strong>{fourGridPlan.mode}</strong>
          </div>
          <div className="tag-panel">
            <span>{props.t("Negative Prompt")}</span>
            <strong>{fourGridPlan.negativePrompt}</strong>
          </div>
        </div>
        <div className="pill-list">
          {fourGridPlan.overlays.map((item) => (
            <span key={item} className="soft-pill">
              {item}
            </span>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Four-grid Image Studio")} eyebrow={props.t("Image Grid Studio")}>
        <div className="quad-grid">
          {fourGrid.map((item) => (
            <div key={item.title} className="quad-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
              <p>
                {props.t("Usage:")} {item.usage}
              </p>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Tile Assignment")} eyebrow={props.t("Usage Routing")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Tile")}</th>
                <th>{props.t("Usage")}</th>
                <th>{props.t("Target")}</th>
              </tr>
            </thead>
            <tbody>
              {fourGridPlan.assignments.map((item) => (
                <tr key={item.tile}>
                  <td>{item.tile}</td>
                  <td>{item.usage}</td>
                  <td>{item.target}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="action-row">
          <ActionButton label={props.t("Push Listing To Export")} onClick={props.onPushToExport} />
        </div>
      </SectionCard>
    </div>
  );
}

function ExportCenterView(props: {
  dashboardData: DashboardData;
  selectedReadyProducts: WorkflowProduct[];
  exportHistory: ExportHistoryItem[];
  onExportSelected: () => void;
  t: Translate;
}) {
  const { exportPreview } = props.dashboardData;
  return (
    <div className="page-grid">
      <SectionCard title={props.t("Selected Listings")} eyebrow={props.t("Export Pool")}>
        <div className="pill-list">
          {props.selectedReadyProducts.length ? (
            props.selectedReadyProducts.map((item) => (
              <span key={item.id} className="soft-pill">
                #{item.id} {item.title}
              </span>
            ))
          ) : (
            <span className="soft-pill">{props.t("No listing ready for export yet")}</span>
          )}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Export Preview")} eyebrow={props.t("Preflight")}>
        <div className="tag-grid">
          {exportPreview.summary.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
        <div className="pill-list">
          {exportPreview.columns.map((item) => (
            <span key={item} className="soft-pill">
              {item}
            </span>
          ))}
        </div>
        <div className="action-row">
          <ActionButton label={props.t("Export Selected Listings")} onClick={props.onExportSelected} disabled={!props.selectedReadyProducts.length} />
        </div>
      </SectionCard>
      <SectionCard title={props.t("Export Issues")} eyebrow={props.t("Field Errors")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Listing")}</th>
                <th>{props.t("SKU")}</th>
                <th>{props.t("Field")}</th>
                <th>{props.t("Reason")}</th>
                <th>{props.t("Fix")}</th>
              </tr>
            </thead>
            <tbody>
              {exportPreview.errors.map((row) => (
                <tr key={`${row.listing}-${row.field}`}>
                  <td>{row.listing}</td>
                  <td>{row.sku}</td>
                  <td>{row.field}</td>
                  <td>{row.reason}</td>
                  <td>{row.fix}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Export History")} eyebrow={props.t("Download Queue")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Platform")}</th>
                <th>{props.t("Template")}</th>
                <th>{props.t("Batch")}</th>
                <th>{props.t("Status")}</th>
              </tr>
            </thead>
            <tbody>
              {props.exportHistory.map((row) => (
                <tr key={row.batch}>
                  <td>{row.platform}</td>
                  <td>{row.template}</td>
                  <td>{row.batch}</td>
                  <td>{row.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}

function ExportFieldConfigView(props: { dashboardData: DashboardData; t: Translate }) {
  return (
    <SectionCard title={props.t("Export Field Configuration")} eyebrow="Temu / non_apparel">
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>{props.t("Field Label")}</th>
              <th>{props.t("Source Path")}</th>
              <th>{props.t("Required")}</th>
              <th>{props.t("Default")}</th>
              <th>{props.t("Transform")}</th>
              <th>{props.t("Validator")}</th>
              <th>{props.t("Order")}</th>
            </tr>
          </thead>
          <tbody>
            {props.dashboardData.exportFieldConfig.map((row) => (
              <tr key={row.fieldLabel}>
                <td>{row.fieldLabel}</td>
                <td>{row.sourcePath}</td>
                <td>{row.required}</td>
                <td>{row.defaultValue}</td>
                <td>{row.transform}</td>
                <td>{row.validator}</td>
                <td>{row.order}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  );
}

function CategoryLibraryView(props: { dashboardData: DashboardData; t: Translate }) {
  return (
    <SectionCard title={props.t("Imported Category Tree")} eyebrow={props.t("Template Category Library")}>
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>{props.t("Category ID")}</th>
              <th>{props.t("Category Path")}</th>
              <th>{props.t("Levels")}</th>
              <th>{props.t("Status")}</th>
            </tr>
          </thead>
          <tbody>
            {props.dashboardData.categoryLibrary.map((row) => (
              <tr key={row.categoryId}>
                <td>{row.categoryId}</td>
                <td>{row.categoryPath}</td>
                <td>{row.levelSummary}</td>
                <td>{row.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  );
}

function PackageItemsView(props: { dashboardData: DashboardData; t: Translate }) {
  return (
    <SectionCard title={props.t("Package Item Library")} eyebrow={props.t("Template Package Sheet")}>
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>{props.t("VID")}</th>
              <th>{props.t("Unit")}</th>
              <th>{props.t("Name")}</th>
              <th>{props.t("Status")}</th>
            </tr>
          </thead>
          <tbody>
            {props.dashboardData.packageItems.map((row) => (
              <tr key={row.vid}>
                <td>{row.vid}</td>
                <td>{row.unit}</td>
                <td>{row.name}</td>
                <td>{row.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  );
}

function ModelSettingsView(props: { dashboardData: DashboardData }) {
  return (
    <div className="page-grid two-column">
      {props.dashboardData.modelSettings.map((item) => (
        <SectionCard key={item.title} title={item.title} eyebrow={item.eyebrow}>
          <p>{item.detail}</p>
        </SectionCard>
      ))}
    </div>
  );
}

function PromptSettingsView(props: { dashboardData: DashboardData }) {
  return (
    <div className="page-grid two-column">
      {props.dashboardData.promptSettings.map((item) => (
        <SectionCard key={item.scene} title={item.scene} eyebrow={item.file}>
          <p>{item.detail}</p>
        </SectionCard>
      ))}
    </div>
  );
}

function MembershipView(props: { dashboardData: DashboardData; t: Translate }) {
  const { membership } = props.dashboardData;
  return (
    <div className="page-grid">
      <SectionCard title={props.t("Current Plan")} eyebrow={props.t("Plan Snapshot")}>
        <div className="plan-card">
          <strong>{membership.plan}</strong>
          <p>
            {props.t("Expires at:")} {membership.expiresAt}
          </p>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Usage Meter")} eyebrow={props.t("Usage")}>
        <div className="metric-grid">
          {membership.usage.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
      </SectionCard>
      <SectionCard title={props.t("Feature Access")} eyebrow={props.t("FeatureGate")}>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>{props.t("Capability")}</th>
                <th>{props.t("Status")}</th>
              </tr>
            </thead>
            <tbody>
              {membership.featureAccess.map((item) => (
                <tr key={item.label}>
                  <td>{item.label}</td>
                  <td>{item.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title={props.t("Quota Policy")} eyebrow={props.t("Limiter")}>
        <div className="preview-stack">
          {membership.policies.map((item) => (
            <div key={item.label} className="preview-card">
              <strong>
                {item.label}: {item.value}
              </strong>
              <p>{item.detail}</p>
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}

function renderPage(
  page: WorkspaceKey,
  props: {
    dashboardData: DashboardData;
    selectedProduct: WorkflowProduct;
    analysisData: ProductAnalysisDto | null;
    categoryCandidates: CategoryCandidateDto[];
    detailFallbackUsed: boolean;
    workflowItems: WorkflowProduct[];
    selectedIds: number[];
    statusFilter: StatusFilter;
    exportHistory: ExportHistoryItem[];
    statusLabels: Record<StatusFilter, string>;
    t: Translate;
    onQuickOpen: (page: WorkspaceKey) => void;
    onToggleSelect: (id: number) => void;
    onFilterChange: (value: StatusFilter) => void;
    onOpenProduct: (id: number) => void;
    onBatchAnalyze: () => void;
    onBatchFineOperation: () => void;
    onBatchMutation: () => void;
    onDeleteSelected: () => void;
    onDeleteProduct: (id: number) => void;
    onAddToListingPool: () => void;
    onOpenFourGrid: () => void;
    onGenerateMutations: () => void;
    onPushToExport: () => void;
    onExportSelected: () => void;
  },
) {
  switch (page) {
    case "workspace":
      return (
        <WorkspaceView
          dashboardData={props.dashboardData}
          selectedProduct={props.selectedProduct}
          workflowItems={props.workflowItems}
          onQuickOpen={props.onQuickOpen}
          statusLabels={props.statusLabels}
          t={props.t}
        />
      );
    case "rawInbox":
      return (
        <RawInboxView
          workflowItems={props.workflowItems}
          selectedIds={props.selectedIds}
          statusFilter={props.statusFilter}
          onToggleSelect={props.onToggleSelect}
          onFilterChange={props.onFilterChange}
          onOpenProduct={props.onOpenProduct}
          onBatchAnalyze={props.onBatchAnalyze}
          onBatchFineOperation={props.onBatchFineOperation}
          onBatchMutation={props.onBatchMutation}
          onDeleteSelected={props.onDeleteSelected}
          onDeleteProduct={props.onDeleteProduct}
          statusLabels={props.statusLabels}
          t={props.t}
        />
      );
    case "productDetail":
      return (
        <ProductDetailView
          dashboardData={props.dashboardData}
          selectedProduct={props.selectedProduct}
          analysisData={props.analysisData}
          categoryCandidates={props.categoryCandidates}
          detailFallbackUsed={props.detailFallbackUsed}
          onNextStep={props.onQuickOpen}
          statusLabels={props.statusLabels}
          t={props.t}
        />
      );
    case "fineOperation":
      return <FineOperationView dashboardData={props.dashboardData} onAddToListingPool={props.onAddToListingPool} onOpenFourGrid={props.onOpenFourGrid} t={props.t} />;
    case "lightMutation":
      return <LightMutationView dashboardData={props.dashboardData} onGenerateMutations={props.onGenerateMutations} onOpenExport={props.onQuickOpen.bind(null, "exportCenter")} t={props.t} />;
    case "fourGrid":
      return <FourGridView dashboardData={props.dashboardData} onPushToExport={props.onPushToExport} t={props.t} />;
    case "exportCenter":
      return (
        <ExportCenterView
          dashboardData={props.dashboardData}
          selectedReadyProducts={props.workflowItems.filter((item) => item.status === "ready_to_export")}
          exportHistory={props.exportHistory}
          onExportSelected={props.onExportSelected}
          t={props.t}
        />
      );
    case "exportFieldConfig":
      return <ExportFieldConfigView dashboardData={props.dashboardData} t={props.t} />;
    case "categoryLibrary":
      return <CategoryLibraryView dashboardData={props.dashboardData} t={props.t} />;
    case "packageItems":
      return <PackageItemsView dashboardData={props.dashboardData} t={props.t} />;
    case "modelSettings":
      return <ModelSettingsView dashboardData={props.dashboardData} />;
    case "promptSettings":
      return <PromptSettingsView dashboardData={props.dashboardData} />;
    case "membership":
      return <MembershipView dashboardData={props.dashboardData} t={props.t} />;
    default:
      return null;
  }
}

export default function App() {
  const [locale, setLocale] = useState<Locale>(getInitialLocale);
  const [activePage, setActivePage] = useState<WorkspaceKey>("workspace");
  const [workflowItems, setWorkflowItems] = useState<WorkflowProduct[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [activeProductId, setActiveProductId] = useState<number>(dashboardMockData.rawInbox[0]?.id ?? 1);
  const [analysisData, setAnalysisData] = useState<ProductAnalysisDto | null>(null);
  const [categoryCandidates, setCategoryCandidates] = useState<CategoryCandidateDto[]>([]);
  const [detailFallbackUsed, setDetailFallbackUsed] = useState(false);
  const [actionLog, setActionLog] = useState<WorkflowActionLog[]>([
    { title: "Workflow Booted", detail: "Raw inbox now prefers the real sync API and falls back to local mock data when the backend is unavailable." },
  ]);
  const [exportHistory, setExportHistory] = useState<ExportHistoryItem[]>(dashboardMockData.exportCenter);

  const t = useMemo(() => createTranslator(locale), [locale]);
  const dashboardData = useMemo(() => localizeData(dashboardMockData, locale), [locale]);
  const localizedWorkflowItems = useMemo(() => localizeData(workflowItems, locale), [workflowItems, locale]);
  const localizedActionLog = useMemo(() => localizeData(actionLog, locale), [actionLog, locale]);
  const localizedExportHistory = useMemo(() => localizeData(exportHistory, locale), [exportHistory, locale]);
  const localizedNavigationItems = useMemo(
    () => navigationItems.map((item) => ({ ...item, label: t(item.label), kicker: t(item.kicker) })),
    [t],
  );
  const statusLabels = useMemo<Record<StatusFilter, string>>(
    () => ({
      all: t("All"),
      raw: t("Raw"),
      analyzed: t("Analyzed"),
      category_matched: t("Category Matched"),
      fine_operated: t("Fine Operated"),
      mutation_candidate_ready: t("Mutation Ready"),
      mutated: t("Mutated"),
      ready_to_export: t("Ready To Export"),
      exported: t("Exported"),
      failed: t("Failed"),
    }),
    [t],
  );

  useEffect(() => {
    window.localStorage.setItem(localeStorageKey, locale);
    document.documentElement.lang = locale;
  }, [locale]);

  const pushLog = (title: string, detail: string) => {
    setActionLog((current) => [{ title, detail }, ...current].slice(0, 6));
  };

  const loadRawProducts = async (options?: { silent?: boolean; preserveSelection?: boolean }) => {
    try {
      const response = await apiClient.listRawProducts();
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = (await response.json()) as RawProductDto[];
      const mapped = data.map(mapRawProductToWorkflowProduct);
      setWorkflowItems(mapped);
      setSelectedIds((current) => {
        if (options?.preserveSelection) {
          const next = current.filter((id) => mapped.some((item) => item.id === id));
          return next.length ? next : mapped[0] ? [mapped[0].id] : [];
        }
        return mapped[0] ? [mapped[0].id] : [];
      });
      setActiveProductId((current) => {
        if (mapped.some((item) => item.id === current)) {
          return current;
        }
        return mapped[0]?.id ?? dashboardMockData.rawInbox[0]?.id ?? 1;
      });
      if (!options?.silent) {
        pushLog("Raw Inbox Synced", `Loaded ${mapped.length} raw product(s) from /api/raw-products.`);
      }
      return true;
    } catch {
      setWorkflowItems(dashboardMockData.rawInbox);
      setSelectedIds((current) => {
        if (options?.preserveSelection) {
          const next = current.filter((id) => dashboardMockData.rawInbox.some((item) => item.id === id));
          return next.length ? next : dashboardMockData.rawInbox[0] ? [dashboardMockData.rawInbox[0].id] : [];
        }
        return dashboardMockData.rawInbox[0] ? [dashboardMockData.rawInbox[0].id] : [];
      });
      setActiveProductId((current) => {
        if (dashboardMockData.rawInbox.some((item) => item.id === current)) {
          return current;
        }
        return dashboardMockData.rawInbox[0]?.id ?? 1;
      });
      if (!options?.silent) {
        pushLog("Fallback To Mock Data", "Backend raw inbox API is unavailable, so the UI is showing local mock rows.");
      }
      return false;
    }
  };

  useEffect(() => {
    let disposed = false;

    const hydrate = async () => {
      if (disposed) {
        return;
      }
      await loadRawProducts();
    };

    void hydrate();

    return () => {
      disposed = true;
    };
  }, []);

  useEffect(() => {
    let disposed = false;

    const loadDetailData = async () => {
      if (!activeProductId) {
        return;
      }

      let usedFallback = false;

      try {
        const response = await apiClient.getProductAnalysis(activeProductId);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        const data = (await response.json()) as ProductAnalysisResponse;
        if (!disposed) {
          setAnalysisData(data as ProductAnalysisDto);
        }
      } catch {
        usedFallback = true;
        if (!disposed) {
          setAnalysisData(null);
        }
      }

      try {
        const response = await apiClient.getCategoryCandidates(activeProductId);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        const data = (await response.json()) as CategoryCandidateResponse[];
        if (!disposed) {
          setCategoryCandidates(data as CategoryCandidateDto[]);
        }
      } catch {
        usedFallback = true;
        if (!disposed) {
          setCategoryCandidates([]);
        }
      }

      if (!disposed) {
        setDetailFallbackUsed(usedFallback);
      }
    };

    void loadDetailData();

    return () => {
      disposed = true;
    };
  }, [activeProductId]);

  const currentNav = localizedNavigationItems.find((item) => item.key === activePage) ?? localizedNavigationItems[0];

  const selectedProduct =
    localizedWorkflowItems.find((item) => item.id === activeProductId) ??
    localizedWorkflowItems[0] ??
    dashboardMockData.rawInbox[0];
  const activeProduct = workflowItems.find((item) => item.id === activeProductId) ?? workflowItems[0] ?? dashboardMockData.rawInbox[0];

  const updateStatus = (ids: number[], status: WorkflowStatus, reason?: string) => {
    setWorkflowItems((current) =>
      current.map((item) => (ids.includes(item.id) ? { ...item, status, failureReason: reason } : item)),
    );
  };

  const toggleSelection = (id: number) => {
    setSelectedIds((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  };

  const openProduct = (id: number) => {
    setActiveProductId(id);
    setActivePage("productDetail");
    pushLog("Open Product Detail", `Focused raw product #${id} and linked ProductDNA, category, and validation panels.`);
  };

  const batchAnalyze = () => {
    void (async () => {
      const completed: number[] = [];
      const matched: number[] = [];
      const failed: number[] = [];

      for (const id of selectedIds) {
        const analyzeResponse = await apiClient.analyzeProduct(id);
        if (!analyzeResponse.ok) {
          failed.push(id);
          continue;
        }
        completed.push(id);

        const matchResponse = await apiClient.matchCategory(id);
        if (matchResponse.ok) {
          matched.push(id);
        }
      }

      await loadRawProducts({ silent: true, preserveSelection: true });
      pushLog(
        "Batch Analyze",
        `Analyzed ${completed.length} selected product(s), matched category for ${matched.length}, failed ${failed.length}.`,
      );
    })();
  };

  const batchFineOperation = () => {
    void (async () => {
      const completed: number[] = [];
      const failed: number[] = [];

      for (const id of selectedIds) {
        const response = await apiClient.runFineOperation(id);
        if (response.ok) {
          completed.push(id);
        } else {
          failed.push(id);
        }
      }

      await loadRawProducts({ silent: true, preserveSelection: true });
      setActivePage("fineOperation");
      pushLog("Batch Fine Operation", `Created fine-operation listings for ${completed.length} product(s), failed ${failed.length}.`);
    })();
  };

  const batchMutation = () => {
    void (async () => {
      const completed: number[] = [];
      const failed: number[] = [];

      for (const id of selectedIds) {
        const response = await apiClient.createMutationCandidates(id);
        if (response.ok) {
          completed.push(id);
        } else {
          failed.push(id);
        }
      }

      await loadRawProducts({ silent: true, preserveSelection: true });
      setActivePage("lightMutation");
      pushLog("Batch Mutation", `Prepared mutation candidates for ${completed.length} product(s), failed ${failed.length}.`);
    })();
  };

  const removeProductsFromState = (ids: number[]) => {
    setWorkflowItems((current) => {
      const next = current.filter((item) => !ids.includes(item.id));
      setSelectedIds((selected) => selected.filter((id) => !ids.includes(id)));
      setActiveProductId((currentId) => {
        if (!ids.includes(currentId)) {
          return currentId;
        }
        return next[0]?.id ?? dashboardMockData.rawInbox[0]?.id ?? 1;
      });
      return next;
    });
  };

  const deleteProduct = async (id: number) => {
    if (!window.confirm(`确认删除原始采集箱商品 #${id} 吗？`)) {
      return;
    }

    const response = await apiClient.deleteRawProduct(id);
    if (!response.ok) {
      pushLog("Delete Failed", `Failed to delete raw product #${id}.`);
      return;
    }

    removeProductsFromState([id]);
    await loadRawProducts({ silent: true, preserveSelection: true });
    pushLog("Raw Product Deleted", `Deleted raw product #${id} from the raw inbox.`);
  };

  const deleteSelected = async () => {
    if (!selectedIds.length) {
      return;
    }
    if (!window.confirm(`确认删除已选中的 ${selectedIds.length} 条原始采集数据吗？`)) {
      return;
    }

    const deletedIds: number[] = [];
    for (const id of selectedIds) {
      const response = await apiClient.deleteRawProduct(id);
      if (response.ok) {
        deletedIds.push(id);
      }
    }

    if (!deletedIds.length) {
      pushLog("Delete Failed", "No selected raw products were deleted.");
      return;
    }

    removeProductsFromState(deletedIds);
    await loadRawProducts({ silent: true, preserveSelection: true });
    pushLog("Batch Delete", `Deleted ${deletedIds.length} raw product(s) from the raw inbox.`);
  };

  const addToListingPool = () => {
    if (!activeProduct) {
      return;
    }

    updateStatus([activeProduct.id], "fine_operated");
    pushLog("Listing Pool Updated", `Listing for product #${activeProduct.id} passed title, SKU, and description review.`);
  };

  const openFourGrid = () => {
    setActivePage("fourGrid");
    pushLog("Open Four Grid", "Ready to generate a four-grid plan and assign visual usage per tile.");
  };

  const generateMutations = () => {
    if (!activeProduct) {
      return;
    }

    updateStatus([activeProduct.id], "mutated");
    pushLog("Generate Mutations", `Selected mutation candidates for product #${activeProduct.id} were converted into listing drafts.`);
  };

  const pushToExport = () => {
    if (!activeProduct) {
      return;
    }

    updateStatus([activeProduct.id], "ready_to_export");
    setActivePage("exportCenter");
    pushLog("Ready For Export", `Product #${activeProduct.id} now appears in export preview and queue management.`);
  };

  const exportSelected = () => {
    const readyProducts = workflowItems.filter((item) => item.status === "ready_to_export");
    if (!readyProducts.length) {
      return;
    }

    updateStatus(
      readyProducts.map((item) => item.id),
      "exported",
    );

    const batch = `EXP-UI-${String(exportHistory.length + 1).padStart(3, "0")}`;
    setExportHistory((current) => [
      {
        platform: "Temu",
        template: "Dynamic field mapping",
        batch,
        status: "done",
      },
      ...current,
    ]);
    pushLog("Export Job Created", `Queued ${readyProducts.length} ready listing(s) into batch ${batch}.`);
  };

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <span className="brand-kicker">{t("Cross-border AI Listing")}</span>
          <h1>{t("Listing Control Console")}</h1>
          <p>{t("Phase 2 workflow shell with status routing, batch actions, and export preflight.")}</p>
        </div>
        <div className="locale-switcher" aria-label={t("Language switcher")}>
          <button
            type="button"
            className={locale === "zh-CN" ? "locale-button active" : "locale-button"}
            onClick={() => setLocale("zh-CN")}
          >
            中文
          </button>
          <button
            type="button"
            className={locale === "en" ? "locale-button active" : "locale-button"}
            onClick={() => setLocale("en")}
          >
            EN
          </button>
        </div>
        <nav className="nav-stack" aria-label={t("workspace navigation")}>
          {localizedNavigationItems.map((item) => (
            <button
              key={item.key}
              type="button"
              className={item.key === activePage ? "nav-button active" : "nav-button"}
              onClick={() => setActivePage(item.key)}
            >
              <span>{item.label}</span>
              <small>{item.kicker}</small>
            </button>
          ))}
        </nav>
      </aside>

      <section className="content-shell">
        <header className="hero-panel">
          <div>
            <span className="hero-kicker">{currentNav.kicker}</span>
            <h2>{currentNav.label}</h2>
            <p>{dashboardData.pageDescriptions[activePage]}</p>
          </div>
          <div className="hero-callout">
            <strong>{t("Mock Workflow")}</strong>
            <p>{t("UI state moves through the real API route shape, but all actions remain local mock transitions.")}</p>
          </div>
        </header>

        <SectionCard title={t("Recent Actions")} eyebrow={t("Workflow Log")} className="log-card">
          <div className="preview-stack">
            {localizedActionLog.map((item) => (
              <div key={`${item.title}-${item.detail}`} className="preview-card">
                <strong>{item.title}</strong>
                <p>{item.detail}</p>
              </div>
            ))}
          </div>
        </SectionCard>

        {renderPage(activePage, {
              dashboardData,
              selectedProduct,
              analysisData,
              categoryCandidates,
              detailFallbackUsed,
              workflowItems: localizedWorkflowItems,
              selectedIds,
              statusFilter,
              exportHistory: localizedExportHistory,
              statusLabels,
              t,
              onQuickOpen: setActivePage,
              onToggleSelect: toggleSelection,
              onFilterChange: setStatusFilter,
              onOpenProduct: openProduct,
              onBatchAnalyze: batchAnalyze,
              onBatchFineOperation: batchFineOperation,
              onBatchMutation: batchMutation,
              onDeleteSelected: deleteSelected,
              onDeleteProduct: deleteProduct,
              onAddToListingPool: addToListingPool,
              onOpenFourGrid: openFourGrid,
              onGenerateMutations: generateMutations,
              onPushToExport: pushToExport,
              onExportSelected: exportSelected,
            })}
      </section>
    </main>
  );
}
