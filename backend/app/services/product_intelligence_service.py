from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import AIGenerationLog, ModelProvider, ProductAnalysis, RawProduct
from app.providers.mock_ai_provider import MockAIProvider
from app.schemas.product_intelligence import AnalysisConflict, FieldEvidence, ProductAnalysisResponse, ProductDNA


class ProductIntelligenceService:
    def __init__(self, provider: MockAIProvider | None = None) -> None:
        self.provider = provider or MockAIProvider()

    def analyze_product(self, db: Session, raw_product_id: int) -> ProductAnalysisResponse:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise AppError(
                code="product_not_found",
                message=f"raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        prompt = "Analyze raw product evidence into ProductDNA."
        context = {
            "raw_title": raw_product.raw_title,
            "raw_description": raw_product.raw_description,
            "raw_skus_json": raw_product.raw_skus_json,
            "raw_attributes_json": raw_product.raw_attributes_json,
            "raw_images_json": raw_product.raw_images_json,
            "raw_price": raw_product.raw_price,
            "source_url": raw_product.source_url,
            "page_screenshot_path": raw_product.page_screenshot_path,
        }
        try:
            provider_result = self.provider.generate_text(
                prompt=prompt,
                context=context,
            )
        except Exception as exc:
            self._log_ai_generation(
                db,
                scene="product_analyze",
                prompt=prompt,
                context=context,
                status="error",
                error_message=str(exc),
            )
            raise AppError(
                code="ai_generation_failed",
                message="product analysis generation failed",
                status_code=502,
                details={"raw_product_id": raw_product_id},
            ) from exc

        product_dna = self._build_product_dna(raw_product, provider_result)
        self._log_ai_generation(
            db,
            scene="product_analyze",
            prompt=prompt,
            context=context,
            status="success",
            response_payload=provider_result,
        )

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
        raw_product.status = "analyzed"
        db.commit()
        db.refresh(analysis)
        return self._to_response(analysis)

    def recheck_analysis(self, db: Session, raw_product_id: int) -> ProductAnalysisResponse:
        return self.analyze_product(db, raw_product_id)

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

    def confirm_analysis_field(
        self,
        db: Session,
        raw_product_id: int,
        *,
        field_name: str,
        value: Any,
        confidence: float = 1.0,
        sources: list[str] | None = None,
    ) -> ProductAnalysisResponse:
        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if analysis is None:
            raise AppError(
                code="analysis_not_found",
                message=f"analysis for raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        product_dna = ProductDNA.model_validate_json(analysis.product_dna_json or "{}")
        normalized_field = self._normalize_field_name(field_name)
        self._apply_confirmed_field(product_dna, normalized_field, value)
        product_dna.field_evidence[normalized_field] = FieldEvidence(
            value=value,
            confidence=max(0.0, min(confidence, 1.0)),
            sources=sources or ["manual_confirm"],
        )
        product_dna.manual_review_fields = [item for item in product_dna.manual_review_fields if item != normalized_field]
        product_dna.conflicts = [
            item
            for item in product_dna.conflicts
            if self._normalize_field_name(item.field) != normalized_field
        ]

        analysis.product_dna_json = product_dna.model_dump_json()
        analysis.visual_attributes_json = json.dumps(product_dna.visual_attributes.model_dump(), ensure_ascii=False)
        analysis.text_attributes_json = json.dumps(product_dna.text_attributes.model_dump(), ensure_ascii=False)
        analysis.sku_attributes_json = json.dumps(product_dna.sku_attributes.model_dump(), ensure_ascii=False)
        analysis.confidence_scores_json = json.dumps(product_dna.confidence_scores, ensure_ascii=False)
        analysis.evidence_sources_json = json.dumps(product_dna.evidence_sources, ensure_ascii=False)
        analysis.risk_flags_json = json.dumps(product_dna.risk_flags, ensure_ascii=False)
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is not None and raw_product.status in {None, "raw", "failed"}:
            raw_product.status = "analyzed"
        db.commit()
        db.refresh(analysis)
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

    def _build_product_dna(self, raw_product: RawProduct, provider_result: dict[str, object]) -> ProductDNA:
        product_dna = ProductDNA.model_validate(provider_result)
        product_dna.material = self._dedupe(
            product_dna.visual_attributes.material_guess + product_dna.text_attributes.material_words
        )
        product_dna.functions = self._dedupe(product_dna.text_attributes.function_words[:5])
        product_dna.scenes = self._dedupe(
            product_dna.visual_attributes.scene + product_dna.text_attributes.scene_words
        )
        product_dna.target_users = self._derive_target_users(raw_product)

        product_dna.field_evidence = self._build_field_evidence(raw_product, product_dna)
        product_dna.conflicts = self._detect_conflicts(raw_product, product_dna)
        product_dna.manual_review_fields = self._derive_manual_review_fields(product_dna)
        return product_dna

    def _build_field_evidence(self, raw_product: RawProduct, product_dna: ProductDNA) -> dict[str, FieldEvidence]:
        title_confidence = float(product_dna.confidence_scores.get("title", 0.0))
        sku_confidence = float(product_dna.confidence_scores.get("sku", 0.0))
        color_confidence = 0.82 if product_dna.visual_attributes.colors else 0.35
        material_confidence = 0.68 if product_dna.material else 0.25
        scene_confidence = 0.75 if product_dna.scenes else 0.3

        return {
            "product_name": FieldEvidence(
                value=product_dna.product_identity.product_name,
                confidence=title_confidence,
                sources=["raw_title", "raw_description"],
            ),
            "product_type": FieldEvidence(
                value=product_dna.product_identity.product_type,
                confidence=max(title_confidence - 0.04, 0.0),
                sources=["raw_title", "text_attributes.raw_keywords"],
            ),
            "main_usage": FieldEvidence(
                value=product_dna.product_identity.main_usage,
                confidence=max(title_confidence - 0.06, 0.0),
                sources=["raw_title", "raw_description"],
            ),
            "material": FieldEvidence(
                value=product_dna.material,
                confidence=material_confidence,
                sources=["raw_attributes_json", "raw_description"],
            ),
            "colors": FieldEvidence(
                value=product_dna.visual_attributes.colors,
                confidence=color_confidence,
                sources=["raw_title", "raw_skus_json", "visual_attributes.colors"],
            ),
            "sizes": FieldEvidence(
                value=product_dna.sku_attributes.sizes,
                confidence=sku_confidence,
                sources=["raw_skus_json"],
            ),
            "quantity_options": FieldEvidence(
                value=product_dna.sku_attributes.quantity_options,
                confidence=sku_confidence,
                sources=["raw_skus_json"],
            ),
            "functions": FieldEvidence(
                value=product_dna.functions,
                confidence=max(title_confidence - 0.08, 0.0),
                sources=["raw_description", "text_attributes.function_words"],
            ),
            "scenes": FieldEvidence(
                value=product_dna.scenes,
                confidence=scene_confidence,
                sources=["raw_description", "visual_attributes.scene"],
            ),
            "target_users": FieldEvidence(
                value=product_dna.target_users,
                confidence=0.72 if product_dna.target_users else 0.0,
                sources=["raw_title", "raw_description"],
            ),
            "category_keywords": FieldEvidence(
                value=product_dna.category_keywords,
                confidence=max(title_confidence - 0.05, 0.0),
                sources=["text_attributes.raw_keywords", "title_facts"],
            ),
        }

    def _derive_manual_review_fields(self, product_dna: ProductDNA) -> list[str]:
        manual_review = [
            field_name
            for field_name, evidence in product_dna.field_evidence.items()
            if evidence.confidence < 0.7
        ]
        manual_review.extend(self._normalize_field_name(item.field) for item in product_dna.conflicts if item.need_manual_review)
        return self._dedupe(manual_review)

    def _detect_conflicts(self, raw_product: RawProduct, product_dna: ProductDNA) -> list[AnalysisConflict]:
        conflicts: list[AnalysisConflict] = []
        color_sources = {
            "raw_title": self._extract_colors(str(raw_product.raw_title or "")),
            "raw_skus_json": self._extract_colors(str(raw_product.raw_skus_json or "")),
            "visual_attributes.colors": product_dna.visual_attributes.colors,
        }
        flattened = {color for values in color_sources.values() for color in values}
        if len(flattened) > 1:
            conflicts.append(
                AnalysisConflict(
                    field="colors",
                    values=sorted(flattened),
                    sources=[source for source, values in color_sources.items() if values],
                    need_manual_review=True,
                )
            )
        return conflicts

    def _extract_colors(self, text: str) -> list[str]:
        color_aliases = {
            "black": ["black", "黑色"],
            "white": ["white", "白色"],
            "blue": ["blue", "蓝色", "藍色"],
            "red": ["red", "红色", "紅色"],
            "green": ["green", "绿色", "綠色"],
            "pink": ["pink", "粉色"],
            "gold": ["gold", "金色"],
            "silver": ["silver", "银色", "銀色"],
            "gray": ["gray", "grey", "灰色"],
        }
        lowered = text.lower()
        found: list[str] = []
        for normalized, aliases in color_aliases.items():
            if any(alias.lower() in lowered for alias in aliases):
                found.append(normalized)
        return found

    def _derive_target_users(self, raw_product: RawProduct) -> list[str]:
        text = " ".join(
            [
                str(raw_product.raw_title or ""),
                str(raw_product.raw_description or ""),
            ]
        ).lower()
        candidates = {
            "kids": ["kids", "children", "child"],
            "pets": ["pet", "dog", "cat"],
            "travelers": ["travel", "portable", "outdoor"],
            "office": ["desk", "office"],
        }
        results = [label for label, keywords in candidates.items() if any(keyword in text for keyword in keywords)]
        return self._dedupe(results)

    def _apply_confirmed_field(self, product_dna: ProductDNA, field_name: str, value: Any) -> None:
        if field_name == "product_name":
            product_dna.product_identity.product_name = str(value)
        elif field_name == "product_type":
            product_dna.product_identity.product_type = str(value)
        elif field_name == "main_usage":
            product_dna.product_identity.main_usage = str(value)
        elif field_name == "colors":
            values = self._coerce_list(value)
            product_dna.visual_attributes.colors = values
            product_dna.sku_attributes.colors = values
        elif field_name == "sizes":
            product_dna.sku_attributes.sizes = self._coerce_list(value)
        elif field_name == "quantity_options":
            product_dna.sku_attributes.quantity_options = self._coerce_list(value)
        elif field_name == "material":
            product_dna.material = self._coerce_list(value)
        elif field_name == "functions":
            product_dna.functions = self._coerce_list(value)
        elif field_name == "scenes":
            product_dna.scenes = self._coerce_list(value)
        elif field_name == "target_users":
            product_dna.target_users = self._coerce_list(value)
        elif field_name == "category_keywords":
            product_dna.category_keywords = self._coerce_list(value)
        else:
            raise AppError(
                code="unsupported_analysis_field",
                message=f"analysis field {field_name} is not supported for manual confirmation",
                status_code=400,
                details={"field_name": field_name},
            )

    def _coerce_list(self, value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(item) for item in value]
        if value in (None, ""):
            return []
        return [str(value)]

    def _normalize_field_name(self, field_name: str) -> str:
        return field_name.strip().lower()

    def _dedupe(self, values: list[str]) -> list[str]:
        output: list[str] = []
        for value in values:
            normalized = str(value).strip()
            if normalized and normalized not in output:
                output.append(normalized)
        return output

    def _log_ai_generation(
        self,
        db: Session,
        *,
        scene: str,
        prompt: str,
        context: dict[str, object],
        status: str,
        response_payload: dict[str, object] | None = None,
        error_message: str | None = None,
    ) -> None:
        provider = (
            db.query(ModelProvider)
            .filter(ModelProvider.provider_key == "mock")
            .order_by(ModelProvider.id.desc())
            .first()
        )
        if provider is None:
            provider = ModelProvider(
                provider_key="mock",
                provider_name="MockProvider",
                provider_type="vision_model",
                config_json=json.dumps({"source": "product_intelligence_service"}, ensure_ascii=False),
                is_free=True,
                is_local=True,
                supports_vision=True,
                supports_image=True,
                supports_embedding=True,
                is_enabled=True,
            )
            db.add(provider)
            db.commit()
            db.refresh(provider)

        db.add(
            AIGenerationLog(
                provider_id=provider.id,
                user_id=None,
                scene=scene,
                request_payload_json=json.dumps(
                    {"prompt": prompt, "context": context},
                    ensure_ascii=False,
                ),
                response_payload_json=json.dumps(response_payload, ensure_ascii=False)
                if response_payload is not None
                else None,
                status=status,
                error_message=error_message,
            )
        )
        db.commit()
