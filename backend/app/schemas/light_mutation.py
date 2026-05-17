from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MutationCandidatePayload(BaseModel):
    mutation_name: str
    mutation_type: str
    difference_point: str
    fields_to_change: list[str] = Field(default_factory=list)
    fields_to_inherit: list[str] = Field(default_factory=list)
    need_image_ai: bool = False
    can_use_four_grid_tile: bool = True
    need_profit_recalculate: bool = False


class MutationCandidateResponse(BaseModel):
    id: int
    raw_product_id: int
    mutation_type: str | None
    candidate_data_json: str | None
    score: float | None
    status: str | None
    created_at: datetime
    updated_at: datetime


class GeneratedMutationListing(BaseModel):
    listing_product_id: int
    title_cn: str | None
    title_en: str | None
    category_id: str | None
    mutation_candidate_id: int


class GenerateSelectedMutationsResponse(BaseModel):
    generated_count: int
    listings: list[GeneratedMutationListing] = Field(default_factory=list)
