import { useMemo, useState } from "react";

import { apiClient } from "./lib/api";
import type { ExportHistoryItem, StatusFilter, WorkflowActionLog, WorkflowProduct, WorkflowStatus } from "./lib/types";
import { dashboardMockData, type WorkspaceKey } from "./stores";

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

const statusLabels: Record<StatusFilter, string> = {
  all: "All",
  raw: "Raw",
  analyzed: "Analyzed",
  category_matched: "Category Matched",
  fine_operated: "Fine Operated",
  mutation_candidate_ready: "Mutation Ready",
  mutated: "Mutated",
  ready_to_export: "Ready To Export",
  exported: "Exported",
  failed: "Failed",
};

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

function WorkspaceView(props: {
  selectedProduct: WorkflowProduct;
  workflowItems: WorkflowProduct[];
  onQuickOpen: (page: WorkspaceKey) => void;
}) {
  const { workspace } = dashboardMockData;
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
      <SectionCard title="Workflow Queue" eyebrow="Today">
        <div className="tag-grid">
          {workspace.workQueue.map((item) => (
            <div key={item.label} className="tag-panel">
              <span>{item.label}</span>
              <strong>{item.status === "failed" ? statusCounts.failed : item.count}</strong>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title="Daily Pipeline" eyebrow="Pipeline Pulse">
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
      <SectionCard title="Quota Snapshot" eyebrow="Membership">
        <div className="metric-grid">
          {workspace.quota.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
      </SectionCard>
      <SectionCard title="Workflow Shortcuts" eyebrow="Current Product">
        <div className="action-row">
          <ActionButton label="Open Raw Inbox" onClick={() => props.onQuickOpen("rawInbox")} />
          <ActionButton label="Review Product Detail" onClick={() => props.onQuickOpen("productDetail")} tone="secondary" />
          <ActionButton label="Go To Export Center" onClick={() => props.onQuickOpen("exportCenter")} tone="secondary" />
        </div>
        <div className="preview-card">
          <strong>{props.selectedProduct.title}</strong>
          <p>Current workflow status: {statusLabels[props.selectedProduct.status]}</p>
          <p>API path hint: {apiClient.constructor.name === "ApiClient" ? "/api/products/{id}/fine-operation/preview" : "-"}</p>
        </div>
      </SectionCard>
      <SectionCard title="Watchlist" eyebrow="Pending">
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
}) {
  const filteredItems =
    props.statusFilter === "all"
      ? props.workflowItems
      : props.workflowItems.filter((item) => item.status === props.statusFilter);

  return (
    <div className="page-grid">
      <SectionCard title="Collector Toolbar" eyebrow="Batch Actions">
        <div className="toolbar-row">
          <div className="filter-row">
            {statusOptions.map((item) => (
              <button
                key={item}
                type="button"
                className={item === props.statusFilter ? "filter-chip active" : "filter-chip"}
                onClick={() => props.onFilterChange(item)}
              >
                {statusLabels[item]}
              </button>
            ))}
          </div>
          <div className="action-row">
            <ActionButton label="Batch Analyze" onClick={props.onBatchAnalyze} />
            <ActionButton label="Batch Fine Operation" onClick={props.onBatchFineOperation} tone="secondary" />
            <ActionButton label="Batch Light Mutation" onClick={props.onBatchMutation} tone="secondary" />
          </div>
        </div>
      </SectionCard>
      <SectionCard title="Collected Raw Products" eyebrow="Collector Table">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Select</th>
                <th>Source</th>
                <th>Title</th>
                <th>Screenshot</th>
                <th>SKU</th>
                <th>Status</th>
                <th>Failure Reason</th>
                <th>Open</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((row) => (
                <tr key={row.id}>
                  <td>
                    <input type="checkbox" checked={props.selectedIds.includes(row.id)} onChange={() => props.onToggleSelect(row.id)} />
                  </td>
                  <td>{row.platform}</td>
                  <td>{row.title}</td>
                  <td>{row.screenshot}</td>
                  <td>{row.skuCount}</td>
                  <td>
                    <span className="status-chip">{statusLabels[row.status]}</span>
                  </td>
                  <td>{row.failureReason ?? "-"}</td>
                  <td>
                    <ActionButton label="Open" tone="secondary" onClick={() => props.onOpenProduct(row.id)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}

function ProductDetailView(props: {
  selectedProduct: WorkflowProduct;
  onNextStep: (page: WorkspaceKey) => void;
}) {
  const { productDetail } = dashboardMockData;
  return (
    <div className="detail-layout">
      <SectionCard title="Raw Evidence" eyebrow="Left Rail">
        <div className="preview-card">
          <strong>{props.selectedProduct.title}</strong>
          <p>Status: {statusLabels[props.selectedProduct.status]}</p>
          <p>Screenshot: {props.selectedProduct.screenshot}</p>
        </div>
        <ul className="detail-list">
          {productDetail.evidence.map((item) => (
            <li key={item.label}>
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </li>
          ))}
        </ul>
      </SectionCard>
      <SectionCard title="AI Fields and Category Match" eyebrow="Center Panel">
        <ul className="detail-list">
          {productDetail.generated.map((item) => (
            <li key={item.label}>
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </li>
          ))}
        </ul>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Field</th>
                <th>Confidence</th>
                <th>Sources</th>
              </tr>
            </thead>
            <tbody>
              {productDetail.fieldEvidence.map((item) => (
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
                <th>Candidate Category</th>
                <th>Score</th>
                <th>Matched Keywords</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {productDetail.categoryCandidates.map((item) => (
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
      <SectionCard title="Validation and Usage Estimate" eyebrow="Right Rail">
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
                <th>Validation</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {productDetail.validationResults.map((item) => (
                <tr key={item.label}>
                  <td>{item.label}</td>
                  <td>{item.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="metric-grid">
          {productDetail.usageEstimate.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
        <div className="action-row">
          <ActionButton label="Open Fine Operation" onClick={() => props.onNextStep("fineOperation")} />
          <ActionButton label="Open Four Grid" onClick={() => props.onNextStep("fourGrid")} tone="secondary" />
        </div>
      </SectionCard>
    </div>
  );
}

function FineOperationView(props: {
  onAddToListingPool: () => void;
  onOpenFourGrid: () => void;
}) {
  const { fineOperationPlan } = dashboardMockData;
  return (
    <div className="page-grid">
      <SectionCard title="Operation Plan" eyebrow="Precheck and Actions">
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
      <SectionCard title="Choose Titles and SKU Plan" eyebrow="Review">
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
                <th>SKU Code</th>
                <th>Spec</th>
                <th>Color</th>
                <th>Suggested</th>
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
      <SectionCard title="Checklist" eyebrow="Release Gate">
        <div className="preview-stack">
          {fineOperationPlan.reviewChecklist.map((item) => (
            <div key={item} className="preview-card">
              <p>{item}</p>
            </div>
          ))}
        </div>
        <div className="action-row">
          <ActionButton label="Generate Four Grid" onClick={props.onOpenFourGrid} />
          <ActionButton label="Add To Listing Pool" onClick={props.onAddToListingPool} tone="secondary" />
        </div>
      </SectionCard>
      <div className="page-grid two-column">
        {dashboardMockData.fineOperation.map((item) => (
          <SectionCard key={item.title} title={item.title} eyebrow={item.eyebrow}>
            <p>{item.detail}</p>
          </SectionCard>
        ))}
      </div>
    </div>
  );
}

function LightMutationView(props: {
  onGenerateMutations: () => void;
  onOpenExport: () => void;
}) {
  const { lightMutation } = dashboardMockData;
  return (
    <div className="page-grid">
      <SectionCard title="Mutation Setup" eyebrow="Setup">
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
      <SectionCard title="Candidate List" eyebrow="Select Variants">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Candidate</th>
                <th>Changed Fields</th>
                <th>Needs Image</th>
                <th>Estimated API</th>
                <th>Reuse Strategy</th>
                <th>Status</th>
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
          <ActionButton label="Generate Selected Mutations" onClick={props.onGenerateMutations} />
          <ActionButton label="Open Export Center" onClick={props.onOpenExport} tone="secondary" />
        </div>
      </SectionCard>
      <SectionCard title="Image Assignment" eyebrow="Four-grid Routing">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Variant</th>
                <th>Image Slot</th>
                <th>Source</th>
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
      <SectionCard title="Generated Results" eyebrow="Output">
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

function FourGridView(props: { onPushToExport: () => void }) {
  const { fourGridPlan } = dashboardMockData;
  return (
    <div className="page-grid">
      <SectionCard title="Image Strategy" eyebrow="Grid Plan">
        <div className="tag-grid">
          <div className="tag-panel">
            <span>Mode</span>
            <strong>{fourGridPlan.mode}</strong>
          </div>
          <div className="tag-panel">
            <span>Negative Prompt</span>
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
      <SectionCard title="Four-grid Image Studio" eyebrow="Image Grid Studio">
        <div className="quad-grid">
          {dashboardMockData.fourGrid.map((item) => (
            <div key={item.title} className="quad-card">
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
              <p>Usage: {item.usage}</p>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title="Tile Assignment" eyebrow="Usage Routing">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Tile</th>
                <th>Usage</th>
                <th>Target</th>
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
          <ActionButton label="Push Listing To Export" onClick={props.onPushToExport} />
        </div>
      </SectionCard>
    </div>
  );
}

function ExportCenterView(props: {
  selectedReadyProducts: WorkflowProduct[];
  exportHistory: ExportHistoryItem[];
  onExportSelected: () => void;
}) {
  const { exportPreview } = dashboardMockData;
  return (
    <div className="page-grid">
      <SectionCard title="Selected Listings" eyebrow="Export Pool">
        <div className="pill-list">
          {props.selectedReadyProducts.length ? (
            props.selectedReadyProducts.map((item) => (
              <span key={item.id} className="soft-pill">
                #{item.id} {item.title}
              </span>
            ))
          ) : (
            <span className="soft-pill">No listing ready for export yet</span>
          )}
        </div>
      </SectionCard>
      <SectionCard title="Export Preview" eyebrow="Preflight">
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
          <ActionButton label="Export Selected Listings" onClick={props.onExportSelected} disabled={!props.selectedReadyProducts.length} />
        </div>
      </SectionCard>
      <SectionCard title="Export Issues" eyebrow="Field Errors">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Listing</th>
                <th>SKU</th>
                <th>Field</th>
                <th>Reason</th>
                <th>Fix</th>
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
      <SectionCard title="Export History" eyebrow="Download Queue">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Platform</th>
                <th>Template</th>
                <th>Batch</th>
                <th>Status</th>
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

function ExportFieldConfigView() {
  return (
    <SectionCard title="Export Field Configuration" eyebrow="Temu / non_apparel">
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Field Label</th>
              <th>Source Path</th>
              <th>Required</th>
              <th>Default</th>
              <th>Transform</th>
              <th>Validator</th>
              <th>Order</th>
            </tr>
          </thead>
          <tbody>
            {dashboardMockData.exportFieldConfig.map((row) => (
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

function CategoryLibraryView() {
  return (
    <SectionCard title="Imported Category Tree" eyebrow="Template Category Library">
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Category ID</th>
              <th>Category Path</th>
              <th>Levels</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {dashboardMockData.categoryLibrary.map((row) => (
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

function PackageItemsView() {
  return (
    <SectionCard title="Package Item Library" eyebrow="Template Package Sheet">
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>VID</th>
              <th>Unit</th>
              <th>Name</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {dashboardMockData.packageItems.map((row) => (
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

function ModelSettingsView() {
  return (
    <div className="page-grid two-column">
      {dashboardMockData.modelSettings.map((item) => (
        <SectionCard key={item.title} title={item.title} eyebrow={item.eyebrow}>
          <p>{item.detail}</p>
        </SectionCard>
      ))}
    </div>
  );
}

function PromptSettingsView() {
  return (
    <div className="page-grid two-column">
      {dashboardMockData.promptSettings.map((item) => (
        <SectionCard key={item.scene} title={item.scene} eyebrow={item.file}>
          <p>{item.detail}</p>
        </SectionCard>
      ))}
    </div>
  );
}

function MembershipView() {
  const { membership } = dashboardMockData;
  return (
    <div className="page-grid">
      <SectionCard title="Current Plan" eyebrow="Plan Snapshot">
        <div className="plan-card">
          <strong>{membership.plan}</strong>
          <p>Expires at: {membership.expiresAt}</p>
        </div>
      </SectionCard>
      <SectionCard title="Usage Meter" eyebrow="Usage">
        <div className="metric-grid">
          {membership.usage.map((item) => (
            <MetricCard key={item.label} {...item} />
          ))}
        </div>
      </SectionCard>
      <SectionCard title="Feature Access" eyebrow="FeatureGate">
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Capability</th>
                <th>Status</th>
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
      <SectionCard title="Quota Policy" eyebrow="Limiter">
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

function renderPage(page: WorkspaceKey, props: {
  selectedProduct: WorkflowProduct;
  workflowItems: WorkflowProduct[];
  selectedIds: number[];
  statusFilter: StatusFilter;
  exportHistory: ExportHistoryItem[];
  onQuickOpen: (page: WorkspaceKey) => void;
  onToggleSelect: (id: number) => void;
  onFilterChange: (value: StatusFilter) => void;
  onOpenProduct: (id: number) => void;
  onBatchAnalyze: () => void;
  onBatchFineOperation: () => void;
  onBatchMutation: () => void;
  onAddToListingPool: () => void;
  onOpenFourGrid: () => void;
  onGenerateMutations: () => void;
  onPushToExport: () => void;
  onExportSelected: () => void;
}) {
  switch (page) {
    case "workspace":
      return <WorkspaceView selectedProduct={props.selectedProduct} workflowItems={props.workflowItems} onQuickOpen={props.onQuickOpen} />;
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
        />
      );
    case "productDetail":
      return <ProductDetailView selectedProduct={props.selectedProduct} onNextStep={props.onQuickOpen} />;
    case "fineOperation":
      return <FineOperationView onAddToListingPool={props.onAddToListingPool} onOpenFourGrid={props.onOpenFourGrid} />;
    case "lightMutation":
      return <LightMutationView onGenerateMutations={props.onGenerateMutations} onOpenExport={props.onQuickOpen.bind(null, "exportCenter")} />;
    case "fourGrid":
      return <FourGridView onPushToExport={props.onPushToExport} />;
    case "exportCenter":
      return (
        <ExportCenterView
          selectedReadyProducts={props.workflowItems.filter((item) => item.status === "ready_to_export")}
          exportHistory={props.exportHistory}
          onExportSelected={props.onExportSelected}
        />
      );
    case "exportFieldConfig":
      return <ExportFieldConfigView />;
    case "categoryLibrary":
      return <CategoryLibraryView />;
    case "packageItems":
      return <PackageItemsView />;
    case "modelSettings":
      return <ModelSettingsView />;
    case "promptSettings":
      return <PromptSettingsView />;
    case "membership":
      return <MembershipView />;
    default:
      return null;
  }
}

export default function App() {
  const [activePage, setActivePage] = useState<WorkspaceKey>("workspace");
  const [workflowItems, setWorkflowItems] = useState<WorkflowProduct[]>(dashboardMockData.rawInbox);
  const [selectedIds, setSelectedIds] = useState<number[]>([dashboardMockData.rawInbox[0]?.id ?? 1]);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [activeProductId, setActiveProductId] = useState<number>(dashboardMockData.rawInbox[0]?.id ?? 1);
  const [actionLog, setActionLog] = useState<WorkflowActionLog[]>([
    { title: "Workflow Booted", detail: "Mock pipeline uses local data plus typed API client placeholders." },
  ]);
  const [exportHistory, setExportHistory] = useState<ExportHistoryItem[]>(dashboardMockData.exportCenter);

  const currentNav = navigationItems.find((item) => item.key === activePage)!;
  const selectedProduct = workflowItems.find((item) => item.id === activeProductId) ?? workflowItems[0];

  const pushLog = (title: string, detail: string) => {
    setActionLog((current) => [{ title, detail }, ...current].slice(0, 6));
  };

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
    updateStatus(selectedIds, "analyzed");
    pushLog("Batch Analyze", `Triggered mock analyze flow for ${selectedIds.length} selected product(s).`);
  };

  const batchFineOperation = () => {
    updateStatus(selectedIds, "fine_operated");
    setActivePage("fineOperation");
    pushLog("Batch Fine Operation", `Moved ${selectedIds.length} selected product(s) into fine-operation review.`);
  };

  const batchMutation = () => {
    updateStatus(selectedIds, "mutation_candidate_ready");
    setActivePage("lightMutation");
    pushLog("Batch Mutation", `Prepared mutation candidates for ${selectedIds.length} selected product(s).`);
  };

  const addToListingPool = () => {
    if (!selectedProduct) {
      return;
    }
    updateStatus([selectedProduct.id], "fine_operated");
    pushLog("Listing Pool Updated", `Listing for product #${selectedProduct.id} passed title, SKU, and description review.`);
  };

  const openFourGrid = () => {
    setActivePage("fourGrid");
    pushLog("Open Four Grid", "Ready to generate a four-grid plan and assign visual usage per tile.");
  };

  const generateMutations = () => {
    if (!selectedProduct) {
      return;
    }
    updateStatus([selectedProduct.id], "mutated");
    pushLog("Generate Mutations", `Selected mutation candidates for product #${selectedProduct.id} were converted into listing drafts.`);
  };

  const pushToExport = () => {
    if (!selectedProduct) {
      return;
    }
    updateStatus([selectedProduct.id], "ready_to_export");
    setActivePage("exportCenter");
    pushLog("Ready For Export", `Product #${selectedProduct.id} now appears in export preview and queue management.`);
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
          <span className="brand-kicker">Cross-border AI Listing</span>
          <h1>Listing Control Console</h1>
          <p>Phase 2 workflow shell with status routing, batch actions, and export preflight.</p>
        </div>
        <nav className="nav-stack" aria-label="workspace navigation">
          {navigationItems.map((item) => (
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
            <p>{dashboardMockData.pageDescriptions[activePage]}</p>
          </div>
          <div className="hero-callout">
            <strong>Mock Workflow</strong>
            <p>UI state moves through the real API route shape, but all actions remain local mock transitions.</p>
          </div>
        </header>

        <SectionCard title="Recent Actions" eyebrow="Workflow Log" className="log-card">
          <div className="preview-stack">
            {actionLog.map((item) => (
              <div key={`${item.title}-${item.detail}`} className="preview-card">
                <strong>{item.title}</strong>
                <p>{item.detail}</p>
              </div>
            ))}
          </div>
        </SectionCard>

        {renderPage(activePage, {
          selectedProduct,
          workflowItems,
          selectedIds,
          statusFilter,
          exportHistory,
          onQuickOpen: setActivePage,
          onToggleSelect: toggleSelection,
          onFilterChange: setStatusFilter,
          onOpenProduct: openProduct,
          onBatchAnalyze: batchAnalyze,
          onBatchFineOperation: batchFineOperation,
          onBatchMutation: batchMutation,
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
