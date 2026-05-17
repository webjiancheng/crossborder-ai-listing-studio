from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class RawProduct(TimestampMixin, Base):
    __tablename__ = "raw_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_platform: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    raw_title: Mapped[str | None] = mapped_column(Text)
    raw_price: Mapped[float | None] = mapped_column(Float)
    raw_images_json: Mapped[str | None] = mapped_column(Text)
    raw_skus_json: Mapped[str | None] = mapped_column(Text)
    raw_description: Mapped[str | None] = mapped_column(Text)
    raw_attributes_json: Mapped[str | None] = mapped_column(Text)
    page_screenshot_path: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)

    analyses: Mapped[list["ProductAnalysis"]] = relationship(back_populates="raw_product")
    category_matches: Mapped[list["CategoryMatch"]] = relationship(back_populates="raw_product")


class ProductAnalysis(TimestampMixin, Base):
    __tablename__ = "product_analysis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_product_id: Mapped[int] = mapped_column(ForeignKey("raw_products.id"), nullable=False)
    product_dna_json: Mapped[str | None] = mapped_column(Text)
    visual_attributes_json: Mapped[str | None] = mapped_column(Text)
    text_attributes_json: Mapped[str | None] = mapped_column(Text)
    sku_attributes_json: Mapped[str | None] = mapped_column(Text)
    confidence_scores_json: Mapped[str | None] = mapped_column(Text)
    evidence_sources_json: Mapped[str | None] = mapped_column(Text)
    risk_flags_json: Mapped[str | None] = mapped_column(Text)

    raw_product: Mapped[RawProduct] = relationship(back_populates="analyses")


class CategoryMatch(TimestampMixin, Base):
    __tablename__ = "category_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_product_id: Mapped[int] = mapped_column(ForeignKey("raw_products.id"), nullable=False)
    platform: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[str | None] = mapped_column(Text)
    category_name: Mapped[str | None] = mapped_column(Text)
    category_path: Mapped[str | None] = mapped_column(Text)
    candidate_categories_json: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    reason: Mapped[str | None] = mapped_column(Text)
    need_manual_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    raw_product: Mapped[RawProduct] = relationship(back_populates="category_matches")


class Category(TimestampMixin, Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("platform", "template_code", "category_id", name="uq_category_template_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str | None] = mapped_column(Text)
    template_code: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[str] = mapped_column(Text, nullable=False)
    category_name: Mapped[str] = mapped_column(Text, nullable=False)
    category_path: Mapped[str] = mapped_column(Text, nullable=False)
    level_1: Mapped[str | None] = mapped_column(Text)
    level_2: Mapped[str | None] = mapped_column(Text)
    level_3: Mapped[str | None] = mapped_column(Text)
    level_4: Mapped[str | None] = mapped_column(Text)
    level_5: Mapped[str | None] = mapped_column(Text)
    keywords_json: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_leaf: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PackageItem(TimestampMixin, Base):
    __tablename__ = "package_items"
    __table_args__ = (UniqueConstraint("platform", "template_code", "vid", name="uq_package_item_template_vid"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str | None] = mapped_column(Text)
    template_code: Mapped[str | None] = mapped_column(Text)
    vid: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str | None] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    keywords_json: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ListingProduct(TimestampMixin, Base):
    __tablename__ = "listing_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_product_id: Mapped[int] = mapped_column(ForeignKey("raw_products.id"), nullable=False)
    parent_listing_id: Mapped[int | None] = mapped_column(ForeignKey("listing_products.id"))
    mode: Mapped[str | None] = mapped_column(Text)
    mutation_type: Mapped[str | None] = mapped_column(Text)
    platform: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[str | None] = mapped_column(Text)
    main_keyword: Mapped[str | None] = mapped_column(Text)
    seo_keywords_json: Mapped[str | None] = mapped_column(Text)
    title_cn: Mapped[str | None] = mapped_column(Text)
    title_en: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    selling_points_json: Mapped[str | None] = mapped_column(Text)
    package_list_json: Mapped[str | None] = mapped_column(Text)
    notes_json: Mapped[str | None] = mapped_column(Text)
    risk_notes_json: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)

    raw_product: Mapped[RawProduct] = relationship()
    parent_listing: Mapped[ListingProduct | None] = relationship(remote_side=[id])


class Sku(TimestampMixin, Base):
    __tablename__ = "skus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_product_id: Mapped[int] = mapped_column(ForeignKey("listing_products.id"), nullable=False)
    sku_code: Mapped[str | None] = mapped_column(Text)
    platform_sku: Mapped[str | None] = mapped_column(Text)
    spec_name_1: Mapped[str | None] = mapped_column(Text)
    spec_value_1: Mapped[str | None] = mapped_column(Text)
    spec_name_2: Mapped[str | None] = mapped_column(Text)
    spec_value_2: Mapped[str | None] = mapped_column(Text)
    purchase_price: Mapped[float | None] = mapped_column(Float)
    declare_price: Mapped[float | None] = mapped_column(Float)
    suggested_price: Mapped[float | None] = mapped_column(Float)
    stock: Mapped[int | None] = mapped_column(Integer)
    weight: Mapped[float | None] = mapped_column(Float)
    length: Mapped[float | None] = mapped_column(Float)
    width: Mapped[float | None] = mapped_column(Float)
    height: Mapped[float | None] = mapped_column(Float)
    preview_image_id: Mapped[int | None] = mapped_column(Integer)
    preview_image_prompt: Mapped[str | None] = mapped_column(Text)
    package_list_json: Mapped[str | None] = mapped_column(Text)

    listing_product: Mapped[ListingProduct] = relationship()


class ProductImage(TimestampMixin, Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_product_id: Mapped[int] = mapped_column(ForeignKey("listing_products.id"), nullable=False)
    image_type: Mapped[str | None] = mapped_column(Text)
    image_path: Mapped[str | None] = mapped_column(Text)
    source_type: Mapped[str | None] = mapped_column(Text)
    prompt: Mapped[str | None] = mapped_column(Text)
    negative_prompt: Mapped[str | None] = mapped_column(Text)
    model_provider: Mapped[str | None] = mapped_column(Text)
    grid_id: Mapped[int | None] = mapped_column(ForeignKey("image_grids.id"))
    grid_position: Mapped[int | None] = mapped_column(Integer)
    sort_order: Mapped[int | None] = mapped_column(Integer)
    selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    listing_product: Mapped[ListingProduct] = relationship()


class ImageGrid(TimestampMixin, Base):
    __tablename__ = "image_grids"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_product_id: Mapped[int] = mapped_column(ForeignKey("listing_products.id"), nullable=False)
    image_path: Mapped[str | None] = mapped_column(Text)
    image_strategy_json: Mapped[str | None] = mapped_column(Text)
    source_type: Mapped[str | None] = mapped_column(Text)
    prompt: Mapped[str | None] = mapped_column(Text)
    negative_prompt: Mapped[str | None] = mapped_column(Text)
    model_provider: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)

    listing_product: Mapped[ListingProduct] = relationship()


class ImageGridItem(TimestampMixin, Base):
    __tablename__ = "image_grid_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grid_id: Mapped[int] = mapped_column(ForeignKey("image_grids.id"), nullable=False)
    image_path: Mapped[str | None] = mapped_column(Text)
    grid_position: Mapped[int | None] = mapped_column(Integer)
    usage: Mapped[str | None] = mapped_column(Text)
    assigned_listing_product_id: Mapped[int | None] = mapped_column(ForeignKey("listing_products.id"))
    selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    grid: Mapped[ImageGrid] = relationship()


class MutationCandidate(TimestampMixin, Base):
    __tablename__ = "mutation_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_product_id: Mapped[int] = mapped_column(ForeignKey("raw_products.id"), nullable=False)
    mutation_type: Mapped[str | None] = mapped_column(Text)
    candidate_data_json: Mapped[str | None] = mapped_column(Text)
    score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str | None] = mapped_column(Text)

    raw_product: Mapped[RawProduct] = relationship()


class PromptTemplate(TimestampMixin, Base):
    __tablename__ = "prompt_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_key: Mapped[str | None] = mapped_column(Text)
    template_name: Mapped[str | None] = mapped_column(Text)
    scene: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str | None] = mapped_column(Text)
    variables_json: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ModelProvider(TimestampMixin, Base):
    __tablename__ = "model_providers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_key: Mapped[str | None] = mapped_column(Text)
    provider_name: Mapped[str | None] = mapped_column(Text)
    provider_type: Mapped[str | None] = mapped_column(Text)
    base_url: Mapped[str | None] = mapped_column(Text)
    api_key: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(Text)
    config_json: Mapped[str | None] = mapped_column(Text)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_local: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_text: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_vision: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_image: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_embedding: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AIGenerationLog(TimestampMixin, Base):
    __tablename__ = "ai_generation_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int | None] = mapped_column(ForeignKey("model_providers.id"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    scene: Mapped[str | None] = mapped_column(Text)
    request_payload_json: Mapped[str | None] = mapped_column(Text)
    response_payload_json: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)


class MembershipPlan(TimestampMixin, Base):
    __tablename__ = "membership_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_key: Mapped[str | None] = mapped_column(Text)
    plan_name: Mapped[str | None] = mapped_column(Text)
    rules_json: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    membership_plan_id: Mapped[int | None] = mapped_column(ForeignKey("membership_plans.id"))
    status: Mapped[str | None] = mapped_column(Text)


class UsageRecord(TimestampMixin, Base):
    __tablename__ = "usage_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    usage_type: Mapped[str | None] = mapped_column(Text)
    usage_amount: Mapped[float | None] = mapped_column(Float)
    related_resource_type: Mapped[str | None] = mapped_column(Text)
    related_resource_id: Mapped[int | None] = mapped_column(Integer)
    metadata_json: Mapped[str | None] = mapped_column(Text)


class ExportJob(TimestampMixin, Base):
    __tablename__ = "export_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    listing_product_id: Mapped[int | None] = mapped_column(ForeignKey("listing_products.id"))
    platform: Mapped[str | None] = mapped_column(Text)
    template_key: Mapped[str | None] = mapped_column(Text)
    export_path: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)


class ExportFieldConfig(TimestampMixin, Base):
    __tablename__ = "export_field_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(Text, nullable=False)
    template_code: Mapped[str] = mapped_column(Text, nullable=False)
    field_key: Mapped[str] = mapped_column(Text, nullable=False)
    field_label: Mapped[str] = mapped_column(Text, nullable=False)
    source_entity: Mapped[str | None] = mapped_column(Text)
    source_path: Mapped[str | None] = mapped_column(Text)
    data_type: Mapped[str | None] = mapped_column(Text)
    required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    condition_required: Mapped[str | None] = mapped_column(Text)
    default_value: Mapped[str | None] = mapped_column(Text)
    transform_rule: Mapped[str | None] = mapped_column(Text)
    validator_rule: Mapped[str | None] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_type: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    dedupe_key: Mapped[str | None] = mapped_column(Text)
    payload_json: Mapped[str | None] = mapped_column(Text)
    result_json: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CacheEntry(TimestampMixin, Base):
    __tablename__ = "cache_entries"
    __table_args__ = (UniqueConstraint("cache_type", "cache_key", name="uq_cache_type_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cache_type: Mapped[str] = mapped_column(Text, nullable=False)
    cache_key: Mapped[str] = mapped_column(Text, nullable=False)
    value_json: Mapped[str | None] = mapped_column(Text)
