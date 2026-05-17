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
    recommended_title: str = ""
    risk_note: str = ""


class MutationCandidatePreview(BaseModel):
    mutation_name: str
    mutation_type: str
    difference_point: str
    changed_fields: list[str] = Field(default_factory=list)
    inherited_fields: list[str] = Field(default_factory=list)
    need_image_ai: bool = False
    can_use_four_grid_tile: bool = True
    need_profit_recalculate: bool = False
    image_reuse_hint: str = ""
    estimated_text_cost: float = 0.0
    estimated_image_cost: float = 0.0
    recommended_title: str = ""
    risk_note: str = ""


class MutationCandidateResponse(BaseModel):
    id: int
    raw_product_id: int
    mutation_type: str | None
    candidate_data_json: str | None
    score: float | None
    status: str | None
    selected: bool = False
    preview: MutationCandidatePreview
    created_at: datetime
    updated_at: datetime


class MutationGenerationPreviewResponse(BaseModel):
    raw_product_id: int
    total_candidates: int
    estimated_text_cost: float = 0.0
    estimated_image_cost: float = 0.0
    selected_count: int = 0
    candidates: list[MutationCandidateResponse] = Field(default_factory=list)


class GeneratedMutationListing(BaseModel):
    listing_product_id: int
    parent_listing_id: int | None
    title_cn: str | None
    title_en: str | None
    category_id: str | None
    mutation_candidate_id: int


class GenerateSelectedMutationsResponse(BaseModel):
    generated_count: int
    estimated_text_cost: float = 0.0
    estimated_image_cost: float = 0.0
    listings: list[GeneratedMutationListing] = Field(default_factory=list)
