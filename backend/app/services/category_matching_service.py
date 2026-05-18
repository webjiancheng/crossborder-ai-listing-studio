from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import Category, CategoryMatch, ProductAnalysis, RawProduct
from app.schemas.category_matching import CategoryCandidate, CategoryMatchResponse, CategorySearchResponse
from app.schemas.product_intelligence import ProductDNA


@dataclass(frozen=True)
class MockCategorySeed:
    platform: str
    category_id: str
    category_name: str
    category_path: str
    keywords: list[str]


MOCK_CATEGORY_TREE: list[MockCategorySeed] = [
    MockCategorySeed("temu", "1001", "Water Bottles", "Home & Kitchen > Drinkware > Water Bottles", ["bottle", "travel", "gym", "portable", "water"]),
    MockCategorySeed("temu", "1002", "Coffee Mugs", "Home & Kitchen > Drinkware > Coffee Mugs", ["mug", "ceramic", "cup", "kitchen", "coffee"]),
    MockCategorySeed("temu", "1003", "Storage Boxes", "Home & Kitchen > Storage & Organization > Storage Boxes", ["storage", "box", "organizer", "container"]),
    MockCategorySeed("temu", "1004", "Phone Cases", "Electronics > Mobile Accessories > Phone Cases", ["phone", "case", "iphone", "protective"]),
    MockCategorySeed("temu", "1005", "Table Lamps", "Home & Kitchen > Lighting > Table Lamps", ["lamp", "light", "desk", "bedroom"]),
    MockCategorySeed("temu", "1006", "Travel Bags", "Luggage & Bags > Travel Bags", ["travel", "bag", "portable", "outdoor"]),
    MockCategorySeed("temu", "1007", "Lunch Boxes", "Home & Kitchen > Kitchen Storage > Lunch Boxes", ["lunch", "box", "portable", "food"]),
    MockCategorySeed("temu", "1008", "Beauty Tools", "Beauty & Personal Care > Beauty Tools", ["beauty", "makeup", "tool"]),
    MockCategorySeed("temu", "1009", "Pet Bowls", "Pet Supplies > Feeding > Bowls", ["pet", "bowl", "feeding"]),
    MockCategorySeed("temu", "1010", "Bathroom Accessories", "Home & Kitchen > Bathroom > Accessories", ["bathroom", "soap", "holder"]),
]


class CategoryMatchingService:
    def ensure_mock_categories(self, db: Session) -> None:
        if db.query(Category.id).first() is not None:
            return
        for item in MOCK_CATEGORY_TREE:
            levels = [part.strip() for part in item.category_path.split(">") if part.strip()]
            db.add(
                Category(
                    platform=item.platform,
                    template_code="mock",
                    category_id=item.category_id,
                    category_name=item.category_name,
                    category_path=item.category_path,
                    level_1=levels[0] if len(levels) > 0 else None,
                    level_2=levels[1] if len(levels) > 1 else None,
                    level_3=levels[2] if len(levels) > 2 else None,
                    level_4=levels[3] if len(levels) > 3 else None,
                    level_5=levels[4] if len(levels) > 4 else None,
                    keywords_json=json.dumps(item.keywords),
                    enabled=True,
                    is_leaf=True,
                )
            )
        db.commit()

    def match_category(self, db: Session, raw_product_id: int, platform: str = "temu") -> CategoryMatchResponse:
        raw_product, _, reranked = self._build_candidate_result(db, raw_product_id, platform=platform)
        best = reranked[0]
        need_manual_review = best.confidence < 80

        match = CategoryMatch(
            raw_product_id=raw_product_id,
            platform=platform,
            category_id=best.category_id,
            category_name=best.category_name,
            category_path=best.category_path,
            candidate_categories_json=json.dumps([item.model_dump() for item in reranked]),
            confidence=float(best.confidence),
            reason=best.reason,
            need_manual_review=need_manual_review,
        )
        db.add(match)
        raw_product.status = "category_matched"
        db.commit()
        db.refresh(match)
        return self._to_response(match)

    def get_category_candidates(
        self,
        db: Session,
        raw_product_id: int,
        platform: str = "temu",
        top_n: int = 10,
    ) -> list[CategoryCandidate]:
        _, _, reranked = self._build_candidate_result(db, raw_product_id, platform=platform, top_n=top_n)
        return reranked

    def confirm_category(
        self,
        db: Session,
        raw_product_id: int,
        category_id: str,
        platform: str = "temu",
    ) -> CategoryMatchResponse:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise AppError(
                code="product_not_found",
                message=f"raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        self.ensure_mock_categories(db)
        category = (
            db.query(Category)
            .filter(
                Category.platform == platform,
                Category.category_id == category_id,
                Category.enabled.is_(True),
            )
            .first()
        )
        if category is None:
            raise AppError(
                code="category_not_found",
                message=f"category {category_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id, "category_id": category_id},
            )

        candidates = self.get_category_candidates(db, raw_product_id, platform=platform)
        selected_candidate = next((item for item in candidates if item.category_id == category_id), None)
        if selected_candidate is None:
            selected_candidate = CategoryCandidate(
                category_id=category.category_id,
                category_name=category.category_name,
                category_path=category.category_path,
                confidence=100,
                reason="manually confirmed from local category tree",
                matched_keywords=[],
                risk="",
            )

        match = CategoryMatch(
            raw_product_id=raw_product_id,
            platform=platform,
            category_id=selected_candidate.category_id,
            category_name=selected_candidate.category_name,
            category_path=selected_candidate.category_path,
            candidate_categories_json=json.dumps([item.model_dump() for item in candidates], ensure_ascii=False),
            confidence=float(max(selected_candidate.confidence, 100)),
            reason=f"manual confirmation: {selected_candidate.reason}",
            need_manual_review=False,
        )
        db.add(match)
        raw_product.status = "category_matched"
        db.commit()
        db.refresh(match)
        return self._to_response(match)

    def search_categories(
        self,
        db: Session,
        query: str,
        platform: str = "temu",
        top_n: int = 10,
    ) -> CategorySearchResponse:
        self.ensure_mock_categories(db)
        search_terms = self._normalize_terms([query])
        candidates = self._search_candidates(db, platform, set(search_terms), top_n=top_n)
        reranked = self._rerank_candidates(candidates, set(search_terms))
        return CategorySearchResponse(categories=reranked)

    def _build_candidate_result(
        self,
        db: Session,
        raw_product_id: int,
        *,
        platform: str,
        top_n: int = 10,
    ) -> tuple[RawProduct, ProductDNA, list[CategoryCandidate]]:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise AppError(
                code="product_not_found",
                message=f"raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        latest_analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if latest_analysis is None:
            raise AppError(
                code="analysis_not_found",
                message=f"product_analysis for raw_product {raw_product_id} not found",
                status_code=404,
                details={"raw_product_id": raw_product_id},
            )

        self.ensure_mock_categories(db)
        product_dna = ProductDNA.model_validate_json(latest_analysis.product_dna_json or "{}")
        search_terms = self._build_search_terms(product_dna)
        candidates = self._search_candidates(db, platform, search_terms, top_n=top_n)
        if not candidates:
            raise AppError(
                code="category_candidates_not_found",
                message="no category candidates found",
                status_code=400,
                details={"raw_product_id": raw_product_id, "platform": platform},
            )

        reranked = self._rerank_candidates(candidates, search_terms)
        return raw_product, product_dna, reranked

    def _build_search_terms(self, product_dna: ProductDNA) -> set[str]:
        terms = set(self._normalize_terms(product_dna.category_keywords))
        terms.update(self._normalize_terms(product_dna.text_attributes.raw_keywords))
        terms.update(self._normalize_terms(product_dna.title_facts))
        if product_dna.product_identity.product_name:
            terms.update(self._normalize_terms([product_dna.product_identity.product_name]))
        if product_dna.product_identity.product_type:
            terms.add(product_dna.product_identity.product_type.lower())
        return {term for term in terms if term}

    def _search_candidates(
        self,
        db: Session,
        platform: str,
        search_terms: set[str],
        top_n: int = 10,
    ) -> list[tuple[Category, int]]:
        categories = db.query(Category).filter(Category.platform == platform, Category.enabled.is_(True)).all()
        scored: list[tuple[Category, int]] = []
        for category in categories:
            category_terms = set(self._normalize_terms([category.category_name, category.category_path]))
            category_terms.update(self._normalize_terms(json.loads(category.keywords_json or "[]")))
            hit_count = len(search_terms & category_terms)
            if hit_count == 0:
                for search_term in search_terms:
                    if any(search_term in category_term or category_term in search_term for category_term in category_terms):
                        hit_count += 1
            if hit_count > 0:
                scored.append((category, hit_count))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_n]

    def _rerank_candidates(self, candidates: list[tuple[Category, int]], search_terms: set[str]) -> list[CategoryCandidate]:
        reranked: list[CategoryCandidate] = []
        for category, hit_count in candidates:
            category_terms = set(self._normalize_terms([category.category_name, category.category_path]))
            category_terms.update(self._normalize_terms(json.loads(category.keywords_json or "[]")))
            matched_terms = sorted(term for term in search_terms if any(term in item or item in term for item in category_terms))
            confidence = min(95, 55 + hit_count * 10)
            reranked.append(
                CategoryCandidate(
                    category_id=category.category_id,
                    category_name=category.category_name,
                    category_path=category.category_path,
                    confidence=confidence,
                    reason=f"matched keywords: {', '.join(matched_terms[:5])}" if matched_terms else "matched by mock rerank",
                    matched_keywords=matched_terms[:5],
                    risk="manual review recommended" if confidence < 80 else "",
                )
            )
        reranked.sort(key=lambda item: item.confidence, reverse=True)
        return reranked

    def _normalize_terms(self, values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            for token in str(value).lower().replace(">", " ").replace("/", " ").split():
                token = token.strip(",.:;()[]{}\"'")
                if len(token) >= 2:
                    normalized.append(token)
        return normalized

    def _to_response(self, match: CategoryMatch) -> CategoryMatchResponse:
        candidates = [
            CategoryCandidate.model_validate(item)
            for item in json.loads(match.candidate_categories_json or "[]")
        ]
        matched_keywords = candidates[0].matched_keywords if candidates and candidates[0].category_id == match.category_id else []
        return CategoryMatchResponse(
            id=match.id,
            raw_product_id=match.raw_product_id,
            platform=match.platform,
            category_id=match.category_id,
            category_name=match.category_name,
            category_path=match.category_path,
            candidate_categories_json=match.candidate_categories_json,
            confidence=match.confidence,
            reason=match.reason,
            need_manual_review=match.need_manual_review,
            matched_keywords=matched_keywords,
            candidate_categories=candidates,
            created_at=match.created_at,
            updated_at=match.updated_at,
        )
