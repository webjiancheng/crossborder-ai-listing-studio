from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.database import ProductAnalysis, RawProduct
from app.providers.mock_ai_provider import MockAIProvider
from app.schemas.product_intelligence import ProductAnalysisResponse, ProductDNA


class ProductIntelligenceService:
    def __init__(self, provider: MockAIProvider | None = None) -> None:
        self.provider = provider or MockAIProvider()

    def analyze_product(self, db: Session, raw_product_id: int) -> ProductAnalysisResponse:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise ValueError(f"raw_product {raw_product_id} not found")

        prompt = "Analyze raw product evidence into ProductDNA."
        provider_result = self.provider.generate_text(
            prompt=prompt,
            context={
                "raw_title": raw_product.raw_title,
                "raw_description": raw_product.raw_description,
                "raw_skus_json": raw_product.raw_skus_json,
                "raw_attributes_json": raw_product.raw_attributes_json,
                "raw_images_json": raw_product.raw_images_json,
                "raw_price": raw_product.raw_price,
                "source_url": raw_product.source_url,
                "page_screenshot_path": raw_product.page_screenshot_path,
            },
        )
        product_dna = ProductDNA.model_validate(provider_result)

        analysis = ProductAnalysis(
            raw_product_id=raw_product_id,
            product_dna_json=product_dna.model_dump_json(),
            visual_attributes_json=json.dumps(product_dna.visual_attributes.model_dump()),
            text_attributes_json=json.dumps(product_dna.text_attributes.model_dump()),
            sku_attributes_json=json.dumps(product_dna.sku_attributes.model_dump()),
            confidence_scores_json=json.dumps(product_dna.confidence_scores),
            evidence_sources_json=json.dumps(product_dna.evidence_sources),
            risk_flags_json=json.dumps(product_dna.risk_flags),
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return self._to_response(analysis)

    def get_latest_analysis(self, db: Session, raw_product_id: int) -> ProductAnalysisResponse | None:
        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if analysis is None:
            return None
        return self._to_response(analysis)

    def _to_response(self, analysis: ProductAnalysis) -> ProductAnalysisResponse:
        return ProductAnalysisResponse(
            id=analysis.id,
            raw_product_id=analysis.raw_product_id,
            product_dna=ProductDNA.model_validate_json(analysis.product_dna_json or "{}"),
            visual_attributes_json=analysis.visual_attributes_json,
            text_attributes_json=analysis.text_attributes_json,
            sku_attributes_json=analysis.sku_attributes_json,
            confidence_scores_json=analysis.confidence_scores_json,
            evidence_sources_json=analysis.evidence_sources_json,
            risk_flags_json=analysis.risk_flags_json,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
        )
