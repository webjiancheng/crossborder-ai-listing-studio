from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class FineOperationResult(BaseModel):
    mode: str = "fine_operation"
    category_id: str = ""
    title_cn: str = ""
    title_en: str = ""
    main_keyword: str = ""
    seo_keywords: list[str] = Field(default_factory=list)
    selling_points: list[str] = Field(default_factory=list)
    description: str = ""
    sku_plan: dict[str, object] = Field(default_factory=dict)
    image_plan: dict[str, object] = Field(default_factory=dict)
    package_list: list[str] = Field(default_factory=list)
    price_plan: dict[str, object] = Field(default_factory=dict)
    risk_notes: list[str] = Field(default_factory=list)


class FineOperationResponse(BaseModel):
    listing_product_id: int
    raw_product_id: int
    mode: str
    category_id: str | None
    title_cn: str | None
    title_en: str | None
    description: str | None
    selling_points_json: str | None
    package_list_json: str | None
    status: str | None
    created_at: datetime
    updated_at: datetime
