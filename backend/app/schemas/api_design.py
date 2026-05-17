from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class RawProductCreateRequest(BaseModel):
    source_platform: str | None = None
    source_url: str | None = None
    raw_title: str | None = None
    raw_price: float | None = None
    raw_images_json: str | None = None
    raw_skus_json: str | None = None
    raw_description: str | None = None
    raw_attributes_json: str | None = None
    page_screenshot_path: str | None = None
    status: str | None = "collected"


class RawProductResponse(BaseModel):
    id: int
    source_platform: str | None
    source_url: str | None
    raw_title: str | None
    raw_price: float | None
    raw_images_json: str | None
    raw_skus_json: str | None
    raw_description: str | None
    raw_attributes_json: str | None
    page_screenshot_path: str | None
    status: str | None
    created_at: datetime
    updated_at: datetime


class ProductImageResponse(BaseModel):
    id: int
    listing_product_id: int
    image_type: str | None
    image_path: str | None
    source_type: str | None
    prompt: str | None
    model_provider: str | None
    grid_id: int | None
    grid_position: int | None
    sort_order: int | None
    selected: bool
    created_at: datetime
    updated_at: datetime


class ModelProviderCreateRequest(BaseModel):
    provider_key: str
    provider_name: str
    provider_type: str
    base_url: str | None = None
    api_key: str | None = None
    model_name: str | None = None
    config_json: str | None = None
    is_free: bool = False
    is_local: bool = False
    supports_text: bool = True
    supports_vision: bool = False
    supports_image: bool = False
    supports_embedding: bool = False
    is_enabled: bool = True


class ModelProviderResponse(BaseModel):
    id: int
    provider_key: str | None
    provider_name: str | None
    provider_type: str | None
    base_url: str | None
    api_key_masked: str | None
    model_name: str | None
    config_json: str | None
    is_free: bool
    is_local: bool
    supports_text: bool
    supports_vision: bool
    supports_image: bool
    supports_embedding: bool
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class ModelProviderTestRequest(BaseModel):
    provider_key: str
    task_type: str = "fine_operation"
    model_type: str | None = None
    prompt: str = "ping"
    context: dict[str, object] = Field(default_factory=dict)
    savings_mode: bool = True


class ModelProviderTestResponse(BaseModel):
    provider_key: str
    resolved_provider_key: str
    model_type: str
    fallback_used: bool
    savings_mode: bool
    success: bool
    response_preview: dict[str, object] = Field(default_factory=dict)


class PromptTemplateResponse(BaseModel):
    id: int
    template_key: str | None
    template_name: str | None
    scene: str | None
    content: str | None
    variables_json: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PromptTemplateUpdateRequest(BaseModel):
    content: str
    variables_json: str | None = None
    is_active: bool = True


class MembershipCurrentResponse(BaseModel):
    user_id: int
    plan_key: str
    rules_json: str


class UsageTodayResponse(BaseModel):
    user_id: int
    usage: dict[str, float] = Field(default_factory=dict)


class ExportJobCreateRequest(BaseModel):
    listing_product_id: int
    platform: str
    template_key: str
    user_id: int | None = None


class ExportPreviewRequest(BaseModel):
    listing_product_id: int
    platform: str
    template_key: str
    user_id: int | None = None
    settings: dict[str, object] = Field(default_factory=dict)
    custom: dict[str, object] = Field(default_factory=dict)


class ExportValidationIssueResponse(BaseModel):
    severity: str
    field_key: str
    field_label: str
    source_path: str
    message: str
    listing_product_id: int
    sku_id: int | None = None
    sku_code: str | None = None
    suggestion: str | None = None


class ExportPreviewResponse(BaseModel):
    listing_product_id: int
    platform: str
    template_key: str
    product_count: int
    sku_count: int
    missing_fields: list[str] = Field(default_factory=list)
    risk_fields: list[str] = Field(default_factory=list)
    export_columns: list[str] = Field(default_factory=list)
    issues: list[ExportValidationIssueResponse] = Field(default_factory=list)
    sample_row: dict[str, object | None] = Field(default_factory=dict)


class ExportJobResponse(BaseModel):
    id: int
    user_id: int | None
    listing_product_id: int | None
    platform: str | None
    template_key: str | None
    export_path: str | None
    status: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class ExportFieldConfigPageResponse(BaseModel):
    platform: str
    template_code: str
    fields: list[dict[str, object]]
