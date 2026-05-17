from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ImageGridResponse(BaseModel):
    id: int
    listing_product_id: int
    image_path: str | None
    source_type: str | None
    prompt: str | None
    model_provider: str | None
    status: str | None
    created_at: datetime
    updated_at: datetime


class ImageGridItemResponse(BaseModel):
    id: int
    grid_id: int
    image_path: str | None
    grid_position: int | None
    selected: bool
    created_at: datetime
    updated_at: datetime


class SplitImageGridResponse(BaseModel):
    grid_id: int
    items: list[ImageGridItemResponse] = Field(default_factory=list)
