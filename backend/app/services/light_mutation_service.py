from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.database import CategoryMatch, ListingProduct, MutationCandidate, ProductAnalysis, RawProduct
from app.schemas.light_mutation import (
    GenerateSelectedMutationsResponse,
    GeneratedMutationListing,
    MutationCandidatePayload,
    MutationCandidateResponse,
)
from app.schemas.product_intelligence import ProductDNA


class LightMutationService:
    def create_candidates(self, db: Session, raw_product_id: int) -> list[MutationCandidateResponse]:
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
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Quantity Variant",
                mutation_type="sku_quantity_mutation",
                difference_point=f"Shift package quantity focus to {quantity_options[-1]}",
                fields_to_change=["sku_quantity", "package_list", "price_plan"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_profit_recalculate=True,
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Scene Variant",
                mutation_type="scene_positioning_mutation",
                difference_point=f"Retarget usage scene around {scene_word}",
                fields_to_change=["title_cn", "title_en", "image_prompt"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_image_ai=True,
            ),
            MutationCandidatePayload(
                mutation_name=f"{base_name} Color Variant",
                mutation_type="color_style_mutation",
                difference_point=f"Highlight color option {colors[0] if colors else 'core style'}",
                fields_to_change=["title_cn", "title_en", "sku_color", "image_prompt"],
                fields_to_inherit=["category_id", "material", "base_description", "source_platform"],
                need_image_ai=bool(colors),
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

        db.commit()
        for item in created:
            db.refresh(item)
        return [self._to_candidate_response(item) for item in created]

    def select_candidate(self, db: Session, candidate_id: int) -> MutationCandidateResponse:
        candidate = db.get(MutationCandidate, candidate_id)
        if candidate is None:
            raise ValueError(f"mutation_candidate {candidate_id} not found")
        candidate.status = "selected"
        db.commit()
        db.refresh(candidate)
        return self._to_candidate_response(candidate)

    def generate_selected(self, db: Session) -> GenerateSelectedMutationsResponse:
        selected_candidates = (
            db.query(MutationCandidate)
            .filter(MutationCandidate.status == "selected")
            .order_by(MutationCandidate.id.asc())
            .all()
        )

        listings: list[GeneratedMutationListing] = []
        for candidate in selected_candidates:
            raw_product, _, category_match, product_dna = self._load_context(db, candidate.raw_product_id)
            payload = MutationCandidatePayload.model_validate_json(candidate.candidate_data_json or "{}")
            listing = ListingProduct(
                raw_product_id=raw_product.id,
                parent_listing_id=None,
                mode="light_mutation",
                mutation_type=payload.mutation_type,
                platform=category_match.platform,
                category_id=category_match.category_id,
                title_cn=f"{product_dna.product_identity.product_name or raw_product.raw_title or '商品'} - {payload.difference_point}",
                title_en=f"{product_dna.product_identity.product_name or raw_product.raw_title or 'Product'} - {payload.mutation_name}",
                description=f"Light mutation listing based on {payload.mutation_type}. Inherits category and core product facts.",
                selling_points_json=json.dumps(payload.fields_to_change),
                package_list_json=json.dumps(payload.fields_to_inherit),
                status="draft",
            )
            db.add(listing)
            db.flush()

            candidate.status = "generated"
            listings.append(
                GeneratedMutationListing(
                    listing_product_id=listing.id,
                    title_cn=listing.title_cn,
                    title_en=listing.title_en,
                    category_id=listing.category_id,
                    mutation_candidate_id=candidate.id,
                )
            )

        db.commit()
        return GenerateSelectedMutationsResponse(generated_count=len(listings), listings=listings)

    def _load_context(self, db: Session, raw_product_id: int):
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise ValueError(f"raw_product {raw_product_id} not found")

        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if analysis is None:
            raise ValueError(f"product_analysis for raw_product {raw_product_id} not found")

        category_match = (
            db.query(CategoryMatch)
            .filter(CategoryMatch.raw_product_id == raw_product_id)
            .order_by(CategoryMatch.id.desc())
            .first()
        )
        if category_match is None:
            raise ValueError(f"category_match for raw_product {raw_product_id} not found")

        product_dna = ProductDNA.model_validate_json(analysis.product_dna_json or "{}")
        return raw_product, analysis, category_match, product_dna

    def _to_candidate_response(self, candidate: MutationCandidate) -> MutationCandidateResponse:
        return MutationCandidateResponse(
            id=candidate.id,
            raw_product_id=candidate.raw_product_id,
            mutation_type=candidate.mutation_type,
            candidate_data_json=candidate.candidate_data_json,
            score=candidate.score,
            status=candidate.status,
            created_at=candidate.created_at,
            updated_at=candidate.updated_at,
        )
