from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.database import Category, CategoryMatch, ProductAnalysis, RawProduct
from app.schemas.category_matching import CategoryCandidate, CategoryMatchResponse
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
            db.add(
                Category(
                    platform=item.platform,
                    category_id=item.category_id,
                    category_name=item.category_name,
                    category_path=item.category_path,
                    keywords_json=json.dumps(item.keywords),
                    is_leaf=True,
                )
            )
        db.commit()

    def match_category(self, db: Session, raw_product_id: int, platform: str = "temu") -> CategoryMatchResponse:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise ValueError(f"raw_product {raw_product_id} not found")

        latest_analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if latest_analysis is None:
            raise ValueError(f"product_analysis for raw_product {raw_product_id} not found")

        self.ensure_mock_categories(db)
        product_dna = ProductDNA.model_validate_json(latest_analysis.product_dna_json or "{}")
        search_terms = self._build_search_terms(product_dna)
        candidates = self._search_candidates(db, platform, search_terms)
        if not candidates:
            raise ValueError("no category candidates found")

        reranked = self._rerank_candidates(candidates, search_terms)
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
        db.commit()
        db.refresh(match)
        return self._to_response(match)

    def _build_search_terms(self, product_dna: ProductDNA) -> set[str]:
        terms = set(self._normalize_terms(product_dna.category_keywords))
        terms.update(self._normalize_terms(product_dna.text_attributes.raw_keywords))
        terms.update(self._normalize_terms(product_dna.title_facts))
        if product_dna.product_identity.product_name:
            terms.update(self._normalize_terms([product_dna.product_identity.product_name]))
        if product_dna.product_identity.product_type:
            terms.add(product_dna.product_identity.product_type.lower())
        return {term for term in terms if term}

    def _search_candidates(self, db: Session, platform: str, search_terms: set[str]) -> list[tuple[Category, int]]:
        categories = db.query(Category).filter(Category.platform == platform).all()
        scored: list[tuple[Category, int]] = []
        for category in categories:
            category_terms = set(self._normalize_terms([category.category_name, category.category_path]))
            category_terms.update(self._normalize_terms(json.loads(category.keywords_json or "[]")))
            hit_count = len(search_terms & category_terms)
            if hit_count > 0:
                scored.append((category, hit_count))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:10]

    def _rerank_candidates(self, candidates: list[tuple[Category, int]], search_terms: set[str]) -> list[CategoryCandidate]:
        reranked: list[CategoryCandidate] = []
        for category, hit_count in candidates:
            matched_terms = sorted(search_terms & set(self._normalize_terms(json.loads(category.keywords_json or "[]"))))
            confidence = min(95, 55 + hit_count * 10)
            reranked.append(
                CategoryCandidate(
                    category_id=category.category_id,
                    category_name=category.category_name,
                    category_path=category.category_path,
                    confidence=confidence,
                    reason=f"matched keywords: {', '.join(matched_terms[:5])}" if matched_terms else "matched by mock rerank",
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
            created_at=match.created_at,
            updated_at=match.updated_at,
        )
