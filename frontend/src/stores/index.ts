export type WorkspaceKey =
  | "workspace"
  | "rawInbox"
  | "productDetail"
  | "fineOperation"
  | "lightMutation"
  | "fourGrid"
  | "exportCenter"
  | "exportFieldConfig"
  | "categoryLibrary"
  | "packageItems"
  | "modelSettings"
  | "promptSettings"
  | "membership";

export const dashboardMockData = {
  pageDescriptions: {
    workspace: "Overview of collection, analysis, image generation, and export rhythm.",
    rawInbox: "Collected raw products with evidence and processing state.",
    productDetail: "Three-column product detail view for evidence, AI fields, and previews.",
    fineOperation: "Placeholder workbench for titles, descriptions, SKUs, and pricing.",
    lightMutation: "Mutation workspace for parent item, candidate list, and generated outputs.",
    fourGrid: "Four-grid image page for composition direction and panel review.",
    exportCenter: "Mock export queue only. No real template export is connected.",
    exportFieldConfig: "Placeholder page for export field configs, required flags, and source paths.",
    categoryLibrary: "Placeholder category tree imported from template sheets.",
    packageItems: "Placeholder package item library imported from the template package sheet.",
    modelSettings: "Model settings placeholders for future provider configuration.",
    promptSettings: "Prompt file placeholders grouped by workflow scene.",
    membership: "Plan snapshot and usage meters for collection, AI, image, and export.",
  } as Record<WorkspaceKey, string>,
  workspace: {
    metrics: [
      { label: "Pending Analysis", value: "24", detail: "Collected items waiting for ProductDNA." },
      { label: "Today Mutations", value: "08", detail: "Candidates are ready for manual selection." },
      { label: "Four-grid Review", value: "13", detail: "Image layouts generated, cover not selected." },
      { label: "Export Success", value: "91%", detail: "Last 24h export queue completion rate." },
    ],
    workQueue: [
      { label: "Today Collected", count: "56", status: "raw" },
      { label: "Pending Analyze", count: "24", status: "analyzed" },
      { label: "Pending Fine Operation", count: "09", status: "fine_operated" },
      { label: "Pending Mutation", count: "08", status: "mutation_candidate_ready" },
      { label: "Pending Export", count: "04", status: "ready_to_export" },
      { label: "Failed Tasks", count: "03", status: "failed" },
    ],
    timeline: [
      { stage: "Collection", detail: "Mixed queue from 1688 and Temu capture.", count: "56" },
      { stage: "Category Match", detail: "Low-confidence matches are flagged for review.", count: "17" },
      { stage: "Fine Operation", detail: "Titles and selling points are under manual review.", count: "09" },
      { stage: "Export Queue", detail: "Validated jobs waiting for spreadsheet writing.", count: "04" },
    ],
    watchlist: ["3 low-confidence categories", "2 export templates missing fields", "1 plan near quota"],
    quota: [
      { label: "Text AI Remaining", value: "33%", detail: "Savings mode keeps local-first routing active." },
      { label: "Image Jobs Remaining", value: "74", detail: "Mutation scenes above quota will be blocked." },
      { label: "Exports Available", value: "Pro", detail: "Free plan does not unlock batch export." },
    ],
  },
  rawInbox: [
    { id: 1, platform: "1688", title: "Portable sports bottle set", screenshot: "raw/1.png", skuCount: "2", status: "raw" },
    { id: 2, platform: "Temu", title: "Travel organizer bag six-piece set", screenshot: "raw/2.png", skuCount: "6", status: "analyzed" },
    { id: 3, platform: "1688", title: "Desk cable clip bundle", screenshot: "raw/3.png", skuCount: "4", status: "category_matched" },
    { id: 4, platform: "Temu", title: "Air fryer pad two-piece set", screenshot: "raw/4.png", skuCount: "3", status: "failed", failureReason: "export field validation failed: category_id missing" },
  ],
  productDetail: {
    evidence: [
      { label: "Raw title", value: "Portable water bottle for gym travel" },
      { label: "Price", value: "CNY 10.00 / 2 SKU options" },
      { label: "Sources", value: "Screenshot, title, SKU specs, product description" },
    ],
    generated: [
      { label: "AI title", value: "Portable Sports Water Bottle Set" },
      { label: "Selling points", value: "Lightweight, leak-resistant, travel and gym ready" },
      { label: "Category", value: "Home & Kitchen > Drinkware > Water Bottles" },
    ],
    categoryCandidates: [
      { categoryPath: "Home & Kitchen > Drinkware > Water Bottles", score: "92", keywords: "bottle, travel, water", reason: "Strong keyword overlap from title and ProductDNA" },
      { categoryPath: "Home & Kitchen > Kitchen Storage > Lunch Boxes", score: "68", keywords: "portable, travel", reason: "Portable use-case overlap only" },
      { categoryPath: "Luggage & Bags > Travel Bags", score: "61", keywords: "travel", reason: "Travel keyword overlap but weak product-type fit" },
    ],
    fieldEvidence: [
      { field: "product_name", confidence: "0.82", sources: "raw_title, raw_description" },
      { field: "colors", confidence: "0.78", sources: "raw_title, raw_skus_json, visual_attributes.colors" },
      { field: "quantity_options", confidence: "0.70", sources: "raw_skus_json" },
    ],
    manualReview: ["colors", "material"],
    conflicts: [{ field: "colors", values: "blue / silver", sources: "title vs sku" }],
    previews: [
      { title: "Main image A", detail: "Highlights transparent body and carrying scene." },
      { title: "Main image B", detail: "Focuses on bag fit and travel use." },
    ],
    bottomStats: [
      { label: "SKU Count", value: "2" },
      { label: "Target Price", value: "$9.99" },
      { label: "Checks", value: "7/8" },
    ],
    usageEstimate: [
      { label: "Text AI", value: "1 call", detail: "Fine operation preview" },
      { label: "Image AI", value: "1 call", detail: "Four-grid generation" },
      { label: "Mutation Cost", value: "2 calls", detail: "Two selected candidates" },
    ],
    validationResults: [
      { label: "Category ID", value: "pass" },
      { label: "Title CN", value: "pass" },
      { label: "Title EN", value: "warning" },
      { label: "Source URL", value: "pass" },
      { label: "Package List", value: "warning" },
    ],
  },
  fineOperation: [
    { eyebrow: "Title Refinement", title: "Titles and Selling Points", detail: "Placeholder block for bilingual titles, search keywords, selling points, and sensitive-word review." },
    { eyebrow: "SKU Strategy", title: "SKU, Pricing, Packaging", detail: "Reserved space for SKU edits, package lists, pricing logic, and size-weight fields." },
    { eyebrow: "Description Blocks", title: "Description Structure", detail: "Placeholder sections for scene copy, material notes, care notes, and package details." },
    { eyebrow: "Review Panel", title: "Manual Review", detail: "Reserved review area for diff checks, release checklist, and validation history." },
  ],
  fineOperationPlan: {
    precheck: [
      { label: "ProductDNA", value: "ready" },
      { label: "Category ID", value: "ready" },
      { label: "Title", value: "ready" },
      { label: "SKU", value: "ready" },
      { label: "Images", value: "missing" },
      { label: "Cost", value: "ready" },
    ],
    operation: [
      { label: "Title Action", value: "rewrite" },
      { label: "Image Action", value: "four_grid" },
      { label: "SKU Action", value: "normalize" },
      { label: "Description Action", value: "short_rewrite" },
      { label: "Estimated API", value: "CNY 0.34" },
    ],
    titleCandidates: [
      "Portable Water Bottle Core Travel Edition",
      "Portable Water Bottle Portable Daily Setup",
      "Portable Water Bottle Compact Utility Version",
    ],
    skuPreview: [
      { skuCode: "SKU-1-1", spec: "Quantity / 1 pc", color: "blue", suggested: "22.00" },
      { skuCode: "SKU-1-2", spec: "Quantity / 2 pcs", color: "blue", suggested: "22.00" },
    ],
    descriptionPreview: [
      "Portable water bottle prepared for Water Bottles category",
      "Core selling points emphasize portability and gym use",
      "Package list includes 1 pc and a blue color option",
    ],
    imageStrategy: [
      "Main image: clean product presentation with travel cue",
      "Four-grid prompt: feature, portability, packaging, quantity",
      "SKU image plan: separate quantity variants",
    ],
    reviewChecklist: [
      "Select one title candidate",
      "Confirm SKU spec names",
      "Confirm package list",
      "Create four-grid image",
      "Add listing to export pool",
    ],
  },
  lightMutation: {
    settings: [
      { label: "Parent Product", value: "Portable water bottle" },
      { label: "Planned Variants", value: "4 candidates" },
      { label: "Need Images", value: "2 candidates" },
      { label: "Estimated Text API", value: "CNY 1.60" },
    ],
    costSummary: [
      { label: "Selected", value: "2" },
      { label: "Text Cost", value: "CNY 0.42" },
      { label: "Image Cost", value: "CNY 0.35" },
      { label: "Reuse Hint", value: "Prefer four-grid reuse when title only changes" },
    ],
    candidates: [
      { title: "Minimal commute edition", needsImage: "No", apiCost: "CNY 0.20", status: "selected", reuse: "Reuse current images", changedFields: "title, seo keywords" },
      { title: "Double-bottle gym kit", needsImage: "Yes", apiCost: "CNY 0.45", status: "pending", reuse: "Need quantity-aligned image", changedFields: "quantity, package list, price" },
      { title: "Kids travel version", needsImage: "Yes", apiCost: "CNY 0.45", status: "review", reuse: "Can reuse four-grid tiles", changedFields: "scene, image prompt" },
    ],
    outputs: [
      { title: "Generated item 1", detail: "Title, selling points, SKU structure, and target price are complete." },
      { title: "Pending item 2", detail: "Waiting for image direction before export." },
    ],
    imageAssignments: [
      { variant: "Minimal commute edition", imageSlot: "main_image", source: "reuse current hero" },
      { variant: "Kids travel version", imageSlot: "tile_4", source: "assign four-grid tile" },
    ],
  },
  fourGrid: [
    { title: "Scene 1", detail: "Flat lay card to show material and color options.", usage: "main_image" },
    { title: "Scene 2", detail: "Handheld frame to show scale and handling.", usage: "carousel_scene" },
    { title: "Scene 3", detail: "In-bag usage frame to reinforce portability.", usage: "carousel_feature" },
    { title: "Scene 4", detail: "Feature label frame for specs and selling points.", usage: "carousel_package" },
  ],
  fourGridPlan: {
    mode: "single_product_carousel",
    negativePrompt: "no logo, no watermark, no brand name, no extra products, no unreadable text, no distorted object, no wrong quantity",
    overlays: ["selling_point", "quantity_tag", "size_label", "package_label"],
    assignments: [
      { tile: "Tile 1", usage: "main_image", target: "Current listing" },
      { tile: "Tile 2", usage: "carousel_scene", target: "Current listing" },
      { tile: "Tile 3", usage: "carousel_feature", target: "Current listing" },
      { tile: "Tile 4", usage: "carousel_package", target: "Mutation listing B" },
    ],
  },
  exportCenter: [
    { platform: "Temu", template: "General merchandise", batch: "EXP-240517-A", status: "queued" },
    { platform: "SHEIN", template: "Home goods", batch: "EXP-240517-B", status: "ready" },
    { platform: "Temu", template: "Mutation bundle", batch: "EXP-240517-C", status: "done" },
  ],
  exportPreview: {
    summary: [
      { label: "Products", value: "1" },
      { label: "SKUs", value: "2" },
      { label: "Missing Fields", value: "1" },
      { label: "Risk Fields", value: "2" },
    ],
    columns: ["Category ID", "Product Title CN", "Product Title EN", "Suggested Price (CNY)", "Source URL"],
    errors: [
      { listing: "LP-1001", sku: "SKU-2", field: "Category ID", reason: "required field missing", fix: "confirm category match before export" },
      { listing: "LP-1001", sku: "SKU-2", field: "Source URL", reason: "optional but invalid URL", fix: "replace with http or https source link" },
    ],
    history: [
      { batch: "EXP-240516-A", status: "success", detail: "Temu / 1 listing / 2 SKU" },
      { batch: "EXP-240516-B", status: "failed", detail: "Missing category_id on listing LP-1091" },
    ],
  },
  exportFieldConfig: [
    { fieldLabel: "Category ID", sourcePath: "category_match.category_id", required: "Yes", defaultValue: "", transform: "-", validator: "not_empty", order: "1" },
    { fieldLabel: "Product Title CN", sourcePath: "listing.title_cn", required: "Yes", defaultValue: "", transform: "trim|max_length:200", validator: "not_empty", order: "2" },
    { fieldLabel: "Suggested Price (CNY)", sourcePath: "sku.suggested_price", required: "No", defaultValue: "0", transform: "-", validator: "number_min:0", order: "6" },
    { fieldLabel: "Source URL", sourcePath: "raw.source_url", required: "No", defaultValue: "", transform: "-", validator: "url_required", order: "9" },
  ],
  categoryLibrary: [
    { categoryId: "4", categoryPath: "CD and Vinyl > Electronic Music and DJ > Ambient Music", levelSummary: "L1-L3", status: "enabled" },
    { categoryId: "9", categoryPath: "Kitchen > Kitchen Tools > Air Fryer Accessories", levelSummary: "L1-L3", status: "enabled" },
    { categoryId: "12", categoryPath: "Pet Supplies > Decorations > Collar Charms", levelSummary: "L1-L3", status: "enabled" },
  ],
  packageItems: [
    { vid: "222143", unit: "piece", name: "Massager", status: "enabled" },
    { vid: "222158", unit: "piece", name: "Pet Accessory", status: "enabled" },
    { vid: "222301", unit: "set", name: "Air Fryer Pad", status: "enabled" },
  ],
  modelSettings: [
    { eyebrow: "Text Models", title: "Savings-first Routing", detail: "Default order: ollama local text, openrouter free fallback, mock last-resort validation path." },
    { eyebrow: "Image Models", title: "Image Provider Strategy", detail: "Four-grid and mutation image prompts can route to openrouter, comfyui, or mock preview mode." },
    { eyebrow: "BYOK", title: "Provider Config Fields", detail: "Placeholder form for base_url, api_key, model_name, supports_text, supports_vision, supports_image, and supports_embedding." },
    { eyebrow: "Health Check", title: "Provider Test Action", detail: "Reserved block for /api/model-providers/test with prompt ping, response preview, and fallback-used badge." },
    { eyebrow: "Audit", title: "Generation Logs", detail: "Entry point placeholder for masked request logs, failed tasks, retry history, and fallback traces." },
  ],
  promptSettings: [
    { scene: "ProductDNA", file: "product_dna.md", detail: "Prompt used to convert raw evidence into ProductDNA." },
    { scene: "Category Match", file: "category_match.md", detail: "Prompt used for category ranking and confidence reasoning." },
    { scene: "Fine Operation", file: "fine_operation.md", detail: "Prompt entry for titles, descriptions, selling points, and SKU cleanup." },
    { scene: "Title CN", file: "title_cn.md", detail: "Default Chinese title generation prompt with ProductDNA and category path variables." },
    { scene: "Title EN", file: "title_en.md", detail: "Default English title generation prompt with evidence-safe wording rules." },
    { scene: "Title Refine", file: "title_refine.md", detail: "Refinement prompt for improving existing CN and EN titles." },
    { scene: "Light Mutation", file: "light_mutation_generate.md", detail: "Prompt entry for mutation generation and differentiation constraints." },
    { scene: "Light Mutation Title", file: "light_mutation_title.md", detail: "Prompt entry for lightweight variation title generation." },
    { scene: "Image Main", file: "image_main.md", detail: "Default main-image prompt using ProductDNA, category path, and SKU facts." },
    { scene: "Image Four Grid Carousel", file: "image_four_grid_carousel.md", detail: "Prompt entry for current product four-grid carousel image generation." },
    { scene: "Image Four Grid Mutation", file: "image_four_grid_mutation.md", detail: "Prompt entry for mutation-focused four-grid main image generation." },
    { scene: "Image Carousel", file: "image_carousel.md", detail: "Prompt entry for single carousel image generation by image type." },
    { scene: "Image SKU", file: "image_sku.md", detail: "Prompt entry for SKU-specific preview image generation." },
    { scene: "Image Size", file: "image_size.md", detail: "Prompt entry for dimension guide base image generation." },
    { scene: "Image Detail SKU", file: "image_detail_sku.md", detail: "Prompt entry for detail-page SKU overview generation." },
    { scene: "Image Package", file: "image_package.md", detail: "Prompt entry for package-list explanation image generation." },
  ],
  membership: {
    plan: "Professional Plan",
    expiresAt: "2026-06-30 23:59",
    featureAccess: [
      { label: "Fine Operation", value: "enabled" },
      { label: "Light Mutation", value: "enabled" },
      { label: "Deep Mutation", value: "enabled" },
      { label: "Custom Prompt", value: "enabled" },
      { label: "Custom Model", value: "enabled" },
      { label: "Local Model", value: "enabled" },
      { label: "Batch Export", value: "enabled" },
      { label: "Team Features", value: "disabled" },
    ],
    usage: [
      { label: "Collections", value: "2,840", detail: "1,160 actions remaining this month" },
      { label: "Text AI", value: "18,420", detail: "67% of token budget consumed" },
      { label: "Image Jobs", value: "126", detail: "74 generations remaining" },
      { label: "Exports", value: "319", detail: "96% template export success rate" },
    ],
    policies: [
      { label: "Own API Key", value: "enabled", detail: "Platform AI quota is not deducted when user-supplied keys are used." },
      { label: "Savings Mode", value: "enabled", detail: "Prefer local Ollama and free providers before paid fallback." },
      { label: "Upgrade Hint", value: "Pro", detail: "Free plan blocks mutation, export, and image generation." },
    ],
  },
};
