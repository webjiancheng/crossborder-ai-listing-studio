from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import CategoryMatch, ListingProduct, MutationCandidate, ProductAnalysis, RawProduct, Sku
from app.schemas.light_mutation import (
    GenerateSelectedMutationsResponse,
    GeneratedMutationListing,
    MutationCandidatePayload,
    MutationCandidatePreview,
    MutationCandidateResponse,
    MutationGenerationPreviewResponse,
)
from app.schemas.product_intelligence import ProductDNA
from app.services.usage_service import UsageService


class LightMutationService:
    def __init__(self, usage_service: UsageService | None = None) -> None:
        self.usage_service = usage_service or UsageService()

    def list_candidates(self, db: Session, raw_product_id: int) -> list[MutationCandidateResponse]:
        candidates = (
            db.query(MutationCandidate)
            .filter(MutationCandidate.raw_product_id == raw_product_id)
            .order_by(MutationCandidate.id.asc())
            .all()
        )
        return [self._to_candidate_response(item) for item in candidates]

    def preview_generation(
        self,
        db: Session,
        raw_product_id: int,
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> MutationGenerationPreviewResponse:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_light_mutation",
            usage_type="mutation_product",
            amount=1.0,
            use_own_api_key=use_own_api_key,
        )
        candidates = self.list_candidates(db, raw_product_id)
        return MutationGenerationPreviewResponse(
            raw_product_id=raw_product_id,
            total_candidates=len(candidates),
            estimated_text_cost=round(sum(item.preview.estimated_text_cost for item in candidates), 2),
            estimated_image_cost=round(sum(item.preview.estimated_image_cost for item in candidates), 2),
            selected_count=sum(1 for item in candidates if item.selected),
            candidates=candidates,
        )

    def create_candidates(
        self,
        db: Session,
        raw_product_id: int,
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> list[MutationCandidateResponse]:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_light_mutation",
            usage_type="text_ai_call",
            amount=1.0,
            use_own_api_key=use_own_api_key,
        )
        raw_product, _, category_match, product_dna = self._load_context(db, raw_product_id)

        existing = db.query(MutationCandidate).filter(MutationCandidate.raw_product_id == raw_product_id).all()
        if existing:
            return [self._to_candidate_response(item) for item in existing]

        base_name = product_dna.product_identity.product_name or raw_product.raw_title or "Product"
        colors = product_dna.sku_attributes.colors or product_dna.visual_attributes.colors
        quantity_options = product_dna.sku_attributes.quantity_options or ["1 pc", "2 pcs"]
        scene_word = product_dna.product_identity.main_usage or "daily use"

        payloads = [
            MutationCandidatePayload(
                mutation_name=f"{base_name} Keyword Variant",
                mutation_type="title_keyword_mutation",
                difference_point=f"Emphasize category keyword {category_match.category_name or category_match.category_id}",
                fields_to_change=["title_cn", "title_en", "seo_keywords"],
                fields_to_inherit=["category_id", "material", "source_platform", "base_description"],
                need_image_ai=False,
                can_use_four_grid_tile=True,
                recommended_title=f"{base_name} Search Keyword Edition",
                risk_note="Low risk because images can be reused.",
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Quantity Variant",
                mutation_type="sku_quantity_mutation",
                difference_point=f"Shift package quantity focus to {quantity_options[-1]}",
                fields_to_change=["sku_quantity", "package_list", "price_plan"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_profit_recalculate=True,
                need_image_ai=False,
                can_use_four_grid_tile=False,
                recommended_title=f"{base_name} {quantity_options[-1]} Pack",
                risk_note="Need quantity-aligned image or quantity overlay.",
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Scene Variant",
                mutation_type="scene_positioning_mutation",
                difference_point=f"Retarget usage scene around {scene_word}",
                fields_to_change=["title_cn", "title_en", "image_prompt"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_image_ai=True,
                can_use_four_grid_tile=True,
                recommended_title=f"{base_name} {scene_word.title()} Scene",
                risk_note="Scene change may need new hero image.",
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Color Variant",
                mutation_type="color_style_mutation",
                difference_point=f"Highlight color option {colors[0] if colors else 'core style'}",
                fields_to_change=["title_cn", "title_en", "sku_color", "image_prompt"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_image_ai=bool(colors),
                can_use_four_grid_tile=not bool(colors),
                recommended_title=f"{base_name} {colors[0].title() if colors else 'Style'} Variant",
                risk_note="Color mutation should keep image-color consistency.",
            ),
        ]

        created: list[MutationCandidate] = []
        for index, payload in enumerate(payloads, start=1):
            candidate = MutationCandidate(
                raw_product_id=raw_product_id,
                mutation_type=payload.mutation_type,
                candidate_data_json=payload.model_dump_json(),
                score=float(80 - index * 3),
                status="pending",
            )
            db.add(candidate)
            created.append(candidate)

        raw_product.status = "mutation_candidate_ready"
        db.commit()
        for item in created:
            db.refresh(item)
        self.usage_service.record_task_usage(
            db,
            user_id=user_id,
            usage_type="text_ai_call",
            amount=1.0,
            related_resource_type="raw_product",
            related_resource_id=raw_product_id,
            use_own_api_key=use_own_api_key,
        )
        return [self._to_candidate_response(item) for item in created]

    def select_candidate(self, db: Session, candidate_id: int) -> MutationCandidateResponse:
        candidate = db.get(MutationCandidate, candidate_id)
        if candidate is None:
            raise AppError(
                code="mutation_candidate_not_found",
                message=f"mutation_candidate {candidate_id} not found",
                status_code=404,
                details={"candidate_id": candidate_id},
            )
        candidate.status = "selected"
        db.commit()
        db.refresh(candidate)
        return self._to_candidate_response(candidate)

    def generate_selected(
        self,
        db: Session,
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> GenerateSelectedMutationsResponse:
        selected_candidates = (
            db.query(MutationCandidate)
            .filter(MutationCandidate.status == "selected")
            .order_by(MutationCandidate.id.asc())
            .all()
        )
        image_job_count = 0.0
        for candidate in selected_candidates:
            payload = MutationCandidatePayload.model_validate_json(candidate.candidate_data_json or "{}")
            preview = self._build_preview(candidate, payload)
            if preview.need_image_ai:
                image_job_count += 1.0
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_light_mutation",
            usage_type="mutation_product",
            amount=float(len(selected_candidates) or 1),
            use_own_api_key=use_own_api_key,
        )
        if image_job_count:
            self.usage_service.authorize_action(
                db,
                user_id=user_id,
                feature_key="can_use_light_mutation",
                usage_type="image_ai_call",
                amount=image_job_count,
                use_own_api_key=use_own_api_key,
            )

        listings: list[GeneratedMutationListing] = []
        estimated_text_cost = 0.0
        estimated_image_cost = 0.0
        for candidate in selected_candidates:
            raw_product, _, category_match, product_dna = self._load_context(db, candidate.raw_product_id)
            payload = MutationCandidatePayload.model_validate_json(candidate.candidate_data_json or "{}")
            preview = self._build_preview(candidate, payload)
            parent_listing_id = self._resolve_parent_listing_id(db, raw_product.id)

            listing = ListingProduct(
                raw_product_id=raw_product.id,
                parent_listing_id=parent_listing_id,
                mode="light_mutation",
                mutation_type=payload.mutation_type,
                platform=category_match.platform,
                category_id=category_match.category_id,
                title_cn=f"{product_dna.product_identity.product_name or raw_product.raw_title or 'Product'} - {payload.difference_point}",
                title_en=payload.recommended_title or f"{product_dna.product_identity.product_name or raw_product.raw_title or 'Product'} - {payload.mutation_name}",
                description=f"Light mutation listing based on {payload.mutation_type}. Inherits category and core product facts.",
                selling_points_json=json.dumps(payload.fields_to_change, ensure_ascii=False),
                package_list_json=json.dumps(payload.fields_to_inherit, ensure_ascii=False),
                status="draft",
            )
            db.add(listing)
            db.flush()

            if parent_listing_id:
                parent_skus = (
                    db.query(Sku)
                    .filter(Sku.listing_product_id == parent_listing_id)
                    .order_by(Sku.id.asc())
                    .all()
                )
                for row in parent_skus:
                    db.add(
                        Sku(
                            listing_product_id=listing.id,
                            sku_code=row.sku_code,
                            platform_sku=row.platform_sku,
                            spec_name_1=row.spec_name_1,
                            spec_value_1=row.spec_value_1,
                            spec_name_2=row.spec_name_2,
                            spec_value_2=row.spec_value_2,
                            purchase_price=row.purchase_price,
                            declare_price=row.declare_price,
                            suggested_price=row.suggested_price,
                            stock=row.stock,
                            weight=row.weight,
                            length=row.length,
                            width=row.width,
                            height=row.height,
                            preview_image_id=None,
                            preview_image_prompt=row.preview_image_prompt,
                            package_list_json=row.package_list_json,
                        )
                    )

            candidate.status = "generated"
            raw_product.status = "mutated"
            estimated_text_cost += preview.estimated_text_cost
            estimated_image_cost += preview.estimated_image_cost
            listings.append(
                GeneratedMutationListing(
                    listing_product_id=listing.id,
                    parent_listing_id=listing.parent_listing_id,
                    title_cn=listing.title_cn,
                    title_en=listing.title_en,
                    category_id=listing.category_id,
                    mutation_candidate_id=candidate.id,
                )
            )

        db.commit()
        self.usage_service.record_task_usage(
            db,
            user_id=user_id,
            usage_type="mutation_product",
            amount=float(len(listings)),
            related_resource_type="mutation_batch",
            related_resource_id=listings[0].listing_product_id if listings else None,
            use_own_api_key=use_own_api_key,
        )
        if image_job_count:
            self.usage_service.record_task_usage(
                db,
                user_id=user_id,
                usage_type="image_ai_call",
                amount=image_job_count,
                related_resource_type="mutation_batch",
                related_resource_id=listings[0].listing_product_id if listings else None,
                use_own_api_key=use_own_api_key,
            )
        return GenerateSelectedMutationsResponse(
            generated_count=len(listings),
            estimated_text_cost=round(estimated_text_cost, 2),
            estimated_image_cost=round(estimated_image_cost, 2),
            listings=listings,
        )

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

    def _to_candidate_response(self, candidate: MutationCandidate) -> MutationCandidateResponse:
        payload = MutationCandidatePayload.model_validate_json(candidate.candidate_data_json or "{}")
        return MutationCandidateResponse(
            id=candidate.id,
            raw_product_id=candidate.raw_product_id,
            mutation_type=candidate.mutation_type,
            candidate_data_json=candidate.candidate_data_json,
            score=candidate.score,
            status=candidate.status,
            selected=candidate.status == "selected",
            preview=self._build_preview(candidate, payload),
            created_at=candidate.created_at,
            updated_at=candidate.updated_at,
        )

    def _build_preview(self, candidate: MutationCandidate, payload: MutationCandidatePayload) -> MutationCandidatePreview:
        estimated_text_cost = round(0.08 + len(payload.fields_to_change) * 0.02, 2)
        estimated_image_cost = 0.35 if payload.need_image_ai else 0.0
        if payload.need_image_ai:
            image_reuse_hint = "Need new image generation."
        elif payload.can_use_four_grid_tile:
            image_reuse_hint = "Can reuse four-grid tiles or existing visuals."
        else:
            image_reuse_hint = "Prefer quantity or overlay refresh without full regeneration."

        return MutationCandidatePreview(
            mutation_name=payload.mutation_name,
            mutation_type=payload.mutation_type,
            difference_point=payload.difference_point,
            changed_fields=payload.fields_to_change,
            inherited_fields=payload.fields_to_inherit,
            need_image_ai=payload.need_image_ai,
            can_use_four_grid_tile=payload.can_use_four_grid_tile,
            need_profit_recalculate=payload.need_profit_recalculate,
            image_reuse_hint=image_reuse_hint,
            estimated_text_cost=estimated_text_cost,
            estimated_image_cost=estimated_image_cost,
            recommended_title=payload.recommended_title,
            risk_note=payload.risk_note,
        )

    def _resolve_parent_listing_id(self, db: Session, raw_product_id: int) -> int | None:
        listing = (
            db.query(ListingProduct)
            .filter(ListingProduct.raw_product_id == raw_product_id, ListingProduct.mode == "fine_operation")
            .order_by(ListingProduct.id.desc())
            .first()
        )
        return listing.id if listing is not None else None
