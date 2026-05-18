from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import CategoryMatch, ListingProduct, ProductAnalysis, ProductImage, RawProduct, Sku
from app.schemas.fine_operation import (
    DescriptionPreview,
    FineOperationPlan,
    FineOperationPrecheck,
    FineOperationPreviewResponse,
    FineOperationResponse,
    FineOperationResult,
    ImageStrategyPreview,
    SkuPreviewItem,
    TitleCandidateSet,
)
from app.schemas.prompt_output import DescriptionPromptOutput, ImageGridItemOutput, ImagePromptOutput, SkuItemOutput, SkuPromptOutput, TitlePromptOutput
from app.schemas.product_intelligence import ProductDNA
from app.services.prompt_output_binder import PromptOutputBinder
from app.services.usage_service import UsageService


class FineOperationService:
    def __init__(self, binder: PromptOutputBinder | None = None, usage_service: UsageService | None = None) -> None:
        self.binder = binder or PromptOutputBinder()
        self.usage_service = usage_service or UsageService()

    def preview(
        self,
        db: Session,
        raw_product_id: int,
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> FineOperationPreviewResponse:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_fine_operation",
            usage_type="text_ai_call",
            amount=1.0,
            use_own_api_key=use_own_api_key,
        )
        raw_product, _, category_match, product_dna = self._load_context(db, raw_product_id)
        result = self._build_result(raw_product, product_dna, category_match)
        return FineOperationPreviewResponse(
            raw_product_id=raw_product.id,
            category_id=category_match.category_id,
            precheck=result.precheck,
            operation_plan=result.operation_plan,
            title_candidates=result.title_candidates,
            sku_preview=result.sku_preview,
            description_preview=result.description_preview,
            image_strategy=result.image_strategy,
            estimated_api_cost=result.estimated_api_cost,
            risk_notes=result.risk_notes,
        )

    def run(
        self,
        db: Session,
        raw_product_id: int,
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> FineOperationResponse:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_fine_operation",
            usage_type="text_ai_call",
            amount=1.0,
            use_own_api_key=use_own_api_key,
        )
        raw_product, _, category_match, product_dna = self._load_context(db, raw_product_id)
        result = self._build_result(raw_product, product_dna, category_match)

        listing = ListingProduct(
            raw_product_id=raw_product_id,
            mode=result.mode,
            mutation_type="none",
            platform=category_match.platform,
            category_id=result.category_id,
            status="draft",
        )
        db.add(listing)
        db.flush()
        title_output, image_output, sku_output, description_output = self._build_prompt_outputs(result)
        self.binder.bind_title_output(db, listing.id, title_output)
        self.binder.bind_sku_output(db, listing.id, sku_output)
        self.binder.bind_description_output(db, listing.id, description_output)
        self.binder.bind_image_output(db, listing.id, image_output)

        for index, sku in enumerate(
            db.query(Sku).filter(Sku.listing_product_id == listing.id).order_by(Sku.id.asc()).all()
        ):
            source = result.sku_preview[min(index, len(result.sku_preview) - 1)]
            sku.purchase_price = source.purchase_price
            sku.suggested_price = source.suggested_price
            sku.stock = source.stock
            sku.package_list_json = json.dumps(result.package_list, ensure_ascii=False)

        raw_product.status = "fine_operated"
        db.commit()
        db.refresh(listing)
        self.usage_service.record_task_usage(
            db,
            user_id=user_id,
            usage_type="text_ai_call",
            amount=1.0,
            related_resource_type="listing_product",
            related_resource_id=listing.id,
            use_own_api_key=use_own_api_key,
        )
        return self._to_response(listing, result)

    def _load_context(self, db: Session, raw_product_id: int) -> tuple[RawProduct, ProductAnalysis, CategoryMatch, ProductDNA]:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise AppError(
                code="product_not_found",
                message=f"raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if analysis is None:
            raise AppError(
                code="analysis_not_found",
                message=f"product_analysis for raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        category_match = (
            db.query(CategoryMatch)
            .filter(CategoryMatch.raw_product_id == raw_product_id)
            .order_by(CategoryMatch.id.desc())
            .first()
        )
        if category_match is None:
            raise AppError(
                code="category_match_not_found",
                message=f"category_match for raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        product_dna = ProductDNA.model_validate_json(analysis.product_dna_json or "{}")
        return raw_product, analysis, category_match, product_dna

    def _build_result(self, raw_product: RawProduct, product_dna: ProductDNA, category_match: CategoryMatch) -> FineOperationResult:
        main_keyword = product_dna.product_identity.product_type or (product_dna.category_keywords[0] if product_dna.category_keywords else "product")
        colors = product_dna.sku_attributes.colors or product_dna.visual_attributes.colors
        quantity_options = product_dna.sku_attributes.quantity_options or ["1 pc"]
        seo_keywords = list(dict.fromkeys((product_dna.category_keywords + product_dna.text_attributes.raw_keywords)[:6]))
        title_base = product_dna.product_identity.product_name or raw_product.raw_title or "Product"
        scenes = product_dna.scenes or ([product_dna.product_identity.main_usage] if product_dna.product_identity.main_usage else [])
        materials = product_dna.material or product_dna.visual_attributes.material_guess

        precheck = FineOperationPrecheck(
            has_product_dna=True,
            has_category_id=bool(category_match.category_id),
            has_title=bool(raw_product.raw_title),
            has_skus=bool(raw_product.raw_skus_json),
            has_images=bool(raw_product.raw_images_json),
            has_cost=raw_product.raw_price is not None,
            low_confidence_fields=product_dna.manual_review_fields,
        )
        operation_plan = FineOperationPlan(
            title_action="rewrite",
            image_action="four_grid",
            sku_action="normalize",
            description_action="short_rewrite",
            risk_action="review" if precheck.low_confidence_fields or category_match.need_manual_review else "auto_apply",
        )
        title_candidates = TitleCandidateSet(
            title_cn_candidates=[
                f"{title_base} Core Travel Edition",
                f"{title_base} Portable Daily Setup",
                f"{title_base} Compact Utility Version",
            ],
            title_en_candidates=[
                f"{title_base} Travel Edition",
                f"{title_base} Portable Daily Use",
                f"{title_base} Compact Gym Setup",
            ],
            recommended_title_cn=f"{title_base} Core Travel Edition",
            recommended_title_en=f"{title_base} Travel Edition",
            main_keyword=main_keyword,
            seo_keywords=seo_keywords,
        )

        selling_points = [
            f"Based on original product evidence for {title_base}",
            f"Mapped to category {category_match.category_name or category_match.category_id}",
            "Uses only observed SKU and title facts without inventing new functions",
        ]
        description = (
            f"{title_base} is prepared for listing under {category_match.category_name or 'selected category'}. "
            f"Keywords: {', '.join(seo_keywords[:4])}."
        )
        package_list = [quantity_options[0]]
        if colors:
            package_list.append(f"Color option: {colors[0]}")

        sku_preview: list[SkuPreviewItem] = []
        for index, quantity in enumerate(quantity_options, start=1):
            sku_preview.append(
                SkuPreviewItem(
                    sku_code=f"SKU-{raw_product.id}-{index}",
                    spec_name_1="Quantity",
                    spec_value_1=quantity,
                    spec_name_2="Color" if colors else None,
                    spec_value_2=colors[min(index - 1, len(colors) - 1)] if colors else None,
                    purchase_price=raw_product.raw_price,
                    suggested_price=round((raw_product.raw_price or 0) * 2.2, 2) if raw_product.raw_price else None,
                    stock=100,
                )
            )

        description_preview = DescriptionPreview(
            product_summary=f"{title_base} prepared for {category_match.category_name or category_match.category_id}",
            core_selling_points=selling_points,
            usage_scenarios=scenes or ["daily use"],
            specification_notes=[
                f"Primary keyword: {main_keyword}",
                f"SKU count: {len(quantity_options)}",
            ],
            package_list=package_list,
            caution_notes=["Review low-confidence fields before publish"] if precheck.low_confidence_fields else [],
            description=description,
        )
        image_strategy = ImageStrategyPreview(
            main_image_direction=f"Focus on {main_keyword} with clean product presentation",
            four_grid_prompt=(
                f"Create a four-grid product showcase for {title_base}, "
                f"category {category_match.category_name or category_match.category_id}, "
                f"highlight keywords: {', '.join(seo_keywords[:4])}"
            ),
            carousel_plan=[
                "Highlight core feature and quantity option",
                "Show usage scene and portability",
                "Show packaging and included accessories",
            ],
            sku_image_plan=[f"Preview {item.spec_value_1}" for item in sku_preview],
            size_image_plan="Add size and weight callouts in a clean technical frame",
        )
        image_plan = {
            "cover_strategy": image_strategy.main_image_direction,
            "detail_strategy": "Use ProductDNA evidence for detail and usage frames",
            "four_grid_prompt": image_strategy.four_grid_prompt,
        }
        price_plan = {
            "purchase_price": raw_product.raw_price,
            "suggested_price": round((raw_product.raw_price or 0) * 2.2, 2) if raw_product.raw_price else None,
            "pricing_note": "Mock profit suggestion based on source price only",
        }
        estimated_api_cost = round(0.18 + len(sku_preview) * 0.06 + len(seo_keywords) * 0.01, 2)
        risk_notes = ["manual category review required"] if category_match.need_manual_review else []
        if precheck.low_confidence_fields:
            risk_notes.append(f"low-confidence fields: {', '.join(precheck.low_confidence_fields)}")
        if not materials:
            risk_notes.append("material evidence is weak")

        return FineOperationResult(
            category_id=category_match.category_id or "",
            operation_plan=operation_plan,
            title_candidates=title_candidates,
            title_cn=title_candidates.recommended_title_cn,
            title_en=title_candidates.recommended_title_en,
            main_keyword=main_keyword,
            seo_keywords=seo_keywords,
            selling_points=selling_points,
            description_preview=description_preview,
            description=description,
            sku_preview=sku_preview,
            sku_plan={"items": [item.model_dump() for item in sku_preview]},
            image_strategy=image_strategy,
            image_plan=image_plan,
            package_list=package_list,
            price_plan=price_plan,
            precheck=precheck,
            estimated_api_cost=estimated_api_cost,
            risk_notes=risk_notes,
        )

    def _build_prompt_outputs(
        self,
        result: FineOperationResult,
    ) -> tuple[TitlePromptOutput, ImagePromptOutput, SkuPromptOutput, DescriptionPromptOutput]:
        title_output = TitlePromptOutput(
            recommended_title_cn=result.title_cn,
            recommended_title_en=result.title_en,
            title_candidates=result.title_candidates.title_cn_candidates + result.title_candidates.title_en_candidates,
            main_keyword=result.main_keyword,
            seo_keywords=result.seo_keywords,
            keywords_used=result.seo_keywords[:4],
            evidence_sources=["product_dna", "category_match", "raw_title"],
            risk_notes=result.risk_notes,
        )
        image_output = ImagePromptOutput(
            image_strategy=result.image_strategy.main_image_direction,
            main_image_prompt=result.image_strategy.main_image_direction,
            four_grid_prompt=result.image_strategy.four_grid_prompt,
            negative_prompt="no logo, no watermark, no brand name, no distorted object",
            grid_items=[
                ImageGridItemOutput(position=1, usage="main_image"),
                ImageGridItemOutput(position=2, usage="feature"),
                ImageGridItemOutput(position=3, usage="scene"),
                ImageGridItemOutput(position=4, usage="package"),
            ],
            carousel_prompts=result.image_strategy.carousel_plan,
            sku_image_prompts=result.image_strategy.sku_image_plan,
            size_image_prompt=result.image_strategy.size_image_plan,
            package_image_prompt="Show only package-list items in a clean marketplace detail layout.",
        )
        sku_output = SkuPromptOutput(
            spec_name_1=result.sku_preview[0].spec_name_1 or "",
            spec_values_1=[item.spec_value_1 or "" for item in result.sku_preview],
            spec_name_2=result.sku_preview[0].spec_name_2 or "",
            spec_values_2=[item.spec_value_2 or "" for item in result.sku_preview if item.spec_value_2],
            sku_items=[
                SkuItemOutput(
                    sku_code=item.sku_code,
                    spec_value_1=item.spec_value_1 or "",
                    spec_value_2=item.spec_value_2 or "",
                    preview_image_prompt=result.image_strategy.sku_image_plan[index] if index < len(result.image_strategy.sku_image_plan) else "",
                )
                for index, item in enumerate(result.sku_preview)
            ],
        )
        description_output = DescriptionPromptOutput(
            description=result.description,
            selling_points=result.selling_points,
            package_list=result.package_list,
            notes=result.risk_notes,
        )
        return title_output, image_output, sku_output, description_output

    def _to_response(self, listing: ListingProduct, result: FineOperationResult) -> FineOperationResponse:
        return FineOperationResponse(
            listing_product_id=listing.id,
            raw_product_id=listing.raw_product_id,
            mode=listing.mode or "",
            category_id=listing.category_id,
            operation_plan=result.operation_plan,
            title_candidates=result.title_candidates,
            title_cn=listing.title_cn,
            title_en=listing.title_en,
            description_preview=result.description_preview,
            description=listing.description,
            sku_preview=result.sku_preview,
            image_strategy=result.image_strategy,
            estimated_api_cost=result.estimated_api_cost,
            selling_points_json=listing.selling_points_json,
            package_list_json=listing.package_list_json,
            status=listing.status,
            risk_notes=result.risk_notes,
            created_at=listing.created_at,
            updated_at=listing.updated_at,
        )
