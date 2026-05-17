from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CategoryCandidate(BaseModel):
    category_id: str
    category_name: str
    category_path: str
    confidence: int
    reason: str
    matched_keywords: list[str] = Field(default_factory=list)
    risk: str = ""


class BestCategory(BaseModel):
    category_id: str
    category_name: str
    category_path: str
    confidence: int
    reason: str
    matched_keywords: list[str] = Field(default_factory=list)
    risk: str = ""


class CategoryMatchResult(BaseModel):
    best_category: BestCategory
    candidate_categories: list[CategoryCandidate] = Field(default_factory=list)
    need_manual_review: bool


class CategoryMatchResponse(BaseModel):
    id: int
    raw_product_id: int
    platform: str | None
    category_id: str | None
    category_name: str | None
    category_path: str | None
    candidate_categories_json: str | None
    confidence: float | None
    reason: str | None
    need_manual_review: bool
    matched_keywords: list[str] = Field(default_factory=list)
    candidate_categories: list[CategoryCandidate] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ConfirmCategoryRequest(BaseModel):
    category_id: str


class CategorySearchResponse(BaseModel):
    categories: list[CategoryCandidate] = Field(default_factory=list)
