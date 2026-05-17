from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class FineOperationPlan(BaseModel):
    title_action: str = "rewrite"
    image_action: str = "four_grid"
    sku_action: str = "normalize"
    description_action: str = "short_rewrite"
    risk_action: str = "review"


class TitleCandidateSet(BaseModel):
    title_cn_candidates: list[str] = Field(default_factory=list)
    title_en_candidates: list[str] = Field(default_factory=list)
    recommended_title_cn: str = ""
    recommended_title_en: str = ""
    main_keyword: str = ""
    seo_keywords: list[str] = Field(default_factory=list)


class SkuPreviewItem(BaseModel):
    sku_code: str = ""
    spec_name_1: str | None = None
    spec_value_1: str | None = None
    spec_name_2: str | None = None
    spec_value_2: str | None = None
    purchase_price: float | None = None
    suggested_price: float | None = None
    stock: int | None = None


class DescriptionPreview(BaseModel):
    product_summary: str = ""
    core_selling_points: list[str] = Field(default_factory=list)
    usage_scenarios: list[str] = Field(default_factory=list)
    specification_notes: list[str] = Field(default_factory=list)
    package_list: list[str] = Field(default_factory=list)
    caution_notes: list[str] = Field(default_factory=list)
    description: str = ""


class ImageStrategyPreview(BaseModel):
    main_image_direction: str = ""
    four_grid_prompt: str = ""
    carousel_plan: list[str] = Field(default_factory=list)
    sku_image_plan: list[str] = Field(default_factory=list)
    size_image_plan: str = ""


class FineOperationPrecheck(BaseModel):
    has_product_dna: bool = False
    has_category_id: bool = False
    has_title: bool = False
    has_skus: bool = False
    has_images: bool = False
    has_cost: bool = False
    low_confidence_fields: list[str] = Field(default_factory=list)


class FineOperationPreviewResponse(BaseModel):
    raw_product_id: int
    category_id: str | None
    precheck: FineOperationPrecheck
    operation_plan: FineOperationPlan
    title_candidates: TitleCandidateSet
    sku_preview: list[SkuPreviewItem] = Field(default_factory=list)
    description_preview: DescriptionPreview
    image_strategy: ImageStrategyPreview
    estimated_api_cost: float = 0.0
    risk_notes: list[str] = Field(default_factory=list)


class FineOperationResult(BaseModel):
    mode: str = "fine_operation"
    category_id: str = ""
    operation_plan: FineOperationPlan = Field(default_factory=FineOperationPlan)
    title_candidates: TitleCandidateSet = Field(default_factory=TitleCandidateSet)
    title_cn: str = ""
    title_en: str = ""
    main_keyword: str = ""
    seo_keywords: list[str] = Field(default_factory=list)
    selling_points: list[str] = Field(default_factory=list)
    description_preview: DescriptionPreview = Field(default_factory=DescriptionPreview)
    description: str = ""
    sku_preview: list[SkuPreviewItem] = Field(default_factory=list)
    sku_plan: dict[str, object] = Field(default_factory=dict)
    image_strategy: ImageStrategyPreview = Field(default_factory=ImageStrategyPreview)
    image_plan: dict[str, object] = Field(default_factory=dict)
    package_list: list[str] = Field(default_factory=list)
    price_plan: dict[str, object] = Field(default_factory=dict)
    precheck: FineOperationPrecheck = Field(default_factory=FineOperationPrecheck)
    estimated_api_cost: float = 0.0
    risk_notes: list[str] = Field(default_factory=list)


class FineOperationResponse(BaseModel):
    listing_product_id: int
    raw_product_id: int
    mode: str
    category_id: str | None
    operation_plan: FineOperationPlan
    title_candidates: TitleCandidateSet
    title_cn: str | None
    title_en: str | None
    description_preview: DescriptionPreview
    description: str | None
    sku_preview: list[SkuPreviewItem] = Field(default_factory=list)
    image_strategy: ImageStrategyPreview
    estimated_api_cost: float = 0.0
    selling_points_json: str | None
    package_list_json: str | None
    status: str | None
    risk_notes: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
