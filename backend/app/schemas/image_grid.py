from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ImageStrategyItemResponse(BaseModel):
    position: int
    usage: str
    visual_direction: str = ""


class ImageStrategyResponse(BaseModel):
    mode: str = "single_product_carousel"
    main_image_direction: str = ""
    grid_items: list[ImageStrategyItemResponse] = Field(default_factory=list)
    local_overlay_labels: list[str] = Field(default_factory=list)


class CreateImageGridRequest(BaseModel):
    mode: str = "single_product_carousel"


class AssignImageGridItemRequest(BaseModel):
    usage: str
    assigned_listing_product_id: int | None = None


class ImageGridResponse(BaseModel):
    id: int
    listing_product_id: int
    image_path: str | None
    image_strategy: ImageStrategyResponse
    source_type: str | None
    prompt: str | None
    negative_prompt: str | None
    model_provider: str | None
    status: str | None
    created_at: datetime
    updated_at: datetime


class ImageGridItemResponse(BaseModel):
    id: int
    grid_id: int
    image_path: str | None
    grid_position: int | None
    usage: str | None
    assigned_listing_product_id: int | None
    selected: bool
    created_at: datetime
    updated_at: datetime


class SplitImageGridResponse(BaseModel):
    grid_id: int
    items: list[ImageGridItemResponse] = Field(default_factory=list)
