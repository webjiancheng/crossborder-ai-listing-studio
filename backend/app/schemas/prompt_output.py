from __future__ import annotations

from pydantic import BaseModel, Field


class TitlePromptOutput(BaseModel):
    recommended_title_cn: str = ""
    recommended_title_en: str = ""
    title_candidates: list[str] = Field(default_factory=list)
    main_keyword: str = ""
    seo_keywords: list[str] = Field(default_factory=list)
    keywords_used: list[str] = Field(default_factory=list)
    evidence_sources: list[str] = Field(default_factory=list)
    risk_notes: list[str] = Field(default_factory=list)


class ImageGridItemOutput(BaseModel):
    position: int
    usage: str = ""


class ImagePromptOutput(BaseModel):
    image_strategy: str = ""
    main_image_prompt: str = ""
    four_grid_prompt: str = ""
    negative_prompt: str = ""
    grid_items: list[ImageGridItemOutput] = Field(default_factory=list)
    carousel_prompts: list[str] = Field(default_factory=list)
    sku_image_prompts: list[str] = Field(default_factory=list)
    size_image_prompt: str = ""
    package_image_prompt: str = ""


class SkuItemOutput(BaseModel):
    sku_code: str = ""
    spec_value_1: str = ""
    spec_value_2: str = ""
    preview_image_prompt: str = ""


class SkuPromptOutput(BaseModel):
    spec_name_1: str = ""
    spec_values_1: list[str] = Field(default_factory=list)
    spec_name_2: str = ""
    spec_values_2: list[str] = Field(default_factory=list)
    sku_items: list[SkuItemOutput] = Field(default_factory=list)


class DescriptionPromptOutput(BaseModel):
    description: str = ""
    selling_points: list[str] = Field(default_factory=list)
    package_list: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
