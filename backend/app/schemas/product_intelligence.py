from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ProductIdentity(BaseModel):
    product_name: str = ""
    product_type: str = ""
    main_usage: str = ""


class VisualAttributes(BaseModel):
    shape: str = ""
    colors: list[str] = Field(default_factory=list)
    material_guess: list[str] = Field(default_factory=list)
    visible_quantity: str = ""
    scene: list[str] = Field(default_factory=list)


class TextAttributes(BaseModel):
    raw_keywords: list[str] = Field(default_factory=list)
    function_words: list[str] = Field(default_factory=list)
    scene_words: list[str] = Field(default_factory=list)
    material_words: list[str] = Field(default_factory=list)


class SkuAttributes(BaseModel):
    colors: list[str] = Field(default_factory=list)
    sizes: list[str] = Field(default_factory=list)
    quantity_options: list[str] = Field(default_factory=list)
    style_options: list[str] = Field(default_factory=list)


class ProductDNA(BaseModel):
    product_identity: ProductIdentity = Field(default_factory=ProductIdentity)
    visual_attributes: VisualAttributes = Field(default_factory=VisualAttributes)
    text_attributes: TextAttributes = Field(default_factory=TextAttributes)
    sku_attributes: SkuAttributes = Field(default_factory=SkuAttributes)
    category_keywords: list[str] = Field(default_factory=list)
    title_facts: list[str] = Field(default_factory=list)
    image_prompt_facts: list[str] = Field(default_factory=list)
    sku_facts: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    confidence_scores: dict[str, float] = Field(default_factory=dict)
    evidence_sources: dict[str, str] = Field(default_factory=dict)


class ProductAnalysisResponse(BaseModel):
    id: int
    raw_product_id: int
    product_dna: ProductDNA
    visual_attributes_json: str | None
    text_attributes_json: str | None
    sku_attributes_json: str | None
    confidence_scores_json: str | None
    evidence_sources_json: str | None
    risk_flags_json: str | None
    created_at: datetime
    updated_at: datetime
