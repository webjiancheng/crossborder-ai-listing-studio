import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.products import get_db
from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import Category, ProductAnalysis, RawProduct


class CategoryMatchingApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.db")
        self.engine = create_sqlite_engine(f"sqlite:///{self.database_path}")
        Base.metadata.create_all(self.engine)
        self.app = create_app(
            db_engine=self.engine,
            session_factory=sessionmaker(bind=self.engine, autoflush=False, autocommit=False, future=True),
        )

        def override_get_db():
            session = Session(self.engine)
            try:
                yield session
            finally:
                session.close()

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def _insert_raw_product_with_analysis(self, title: str, category_keywords: list[str]) -> int:
        with Session(self.engine) as session:
            raw_product = RawProduct(
                source_platform="1688",
                source_url="https://example.com/product/1",
                raw_title=title,
                raw_price=9.9,
                raw_skus_json=json.dumps([{"quantity": "1 pc"}]),
                raw_description=title,
                status="collected",
            )
            session.add(raw_product)
            session.flush()
            session.add(
                ProductAnalysis(
                    raw_product_id=raw_product.id,
                    product_dna_json=json.dumps(
                        {
                            "product_identity": {
                                "product_name": title,
                                "product_type": category_keywords[0],
                                "main_usage": category_keywords[0],
                            },
                            "visual_attributes": {"shape": "", "colors": [], "material_guess": [], "visible_quantity": "", "scene": []},
                            "text_attributes": {
                                "raw_keywords": category_keywords,
                                "function_words": category_keywords,
                                "scene_words": [],
                                "material_words": [],
                            },
                            "sku_attributes": {"colors": [], "sizes": [], "quantity_options": [], "style_options": []},
                            "category_keywords": category_keywords,
                            "title_facts": [title],
                            "image_prompt_facts": [],
                            "sku_facts": [],
                            "risk_flags": [],
                            "confidence_scores": {"title": 0.9},
                            "evidence_sources": {"title": title},
                        }
                    ),
                    visual_attributes_json="{}",
                    text_attributes_json="{}",
                    sku_attributes_json="{}",
                    confidence_scores_json="{}",
                    evidence_sources_json="{}",
                    risk_flags_json="[]",
                )
            )
            session.commit()
            return raw_product.id

    def test_match_category_returns_best_match_and_persists(self) -> None:
        raw_product_id = self._insert_raw_product_with_analysis(
            title="Portable water bottle for gym travel",
            category_keywords=["bottle", "travel", "gym", "water"],
        )

        response = self.client.post(f"/api/products/{raw_product_id}/match-category")
        self.assertEqual(201, response.status_code)
        body = response.json()
        self.assertEqual("1001", body["category_id"])
        self.assertEqual("Water Bottles", body["category_name"])
        self.assertFalse(body["need_manual_review"])
        self.assertGreaterEqual(body["confidence"], 80)
        self.assertIn("bottle", body["matched_keywords"])
        self.assertGreaterEqual(len(body["candidate_categories"]), 1)

        with Session(self.engine) as session:
            categories_count = session.scalar(select(func.count()).select_from(Category))
            self.assertEqual(10, categories_count)

    def test_can_fetch_top_10_category_candidates(self) -> None:
        raw_product_id = self._insert_raw_product_with_analysis(
            title="Portable water bottle for gym travel",
            category_keywords=["bottle", "travel", "gym", "water"],
        )

        response = self.client.get(f"/api/products/{raw_product_id}/category-candidates")
        self.assertEqual(200, response.status_code)
        body = response.json()
        self.assertGreaterEqual(len(body), 1)
        self.assertLessEqual(len(body), 10)
        self.assertEqual("1001", body[0]["category_id"])
        self.assertIn("bottle", body[0]["matched_keywords"])

    def test_low_confidence_marks_manual_review(self) -> None:
        raw_product_id = self._insert_raw_product_with_analysis(
            title="Travel accessory",
            category_keywords=["travel"],
        )

        response = self.client.post(f"/api/products/{raw_product_id}/match-category")
        self.assertEqual(201, response.status_code)
        body = response.json()
        self.assertTrue(body["need_manual_review"])
        self.assertLess(body["confidence"], 80)

    def test_user_can_confirm_category(self) -> None:
        raw_product_id = self._insert_raw_product_with_analysis(
            title="Travel accessory",
            category_keywords=["travel"],
        )

        match_response = self.client.post(f"/api/products/{raw_product_id}/match-category")
        self.assertEqual(201, match_response.status_code)
        self.assertTrue(match_response.json()["need_manual_review"])

        confirm_response = self.client.post(
            f"/api/products/{raw_product_id}/confirm-category",
            json={"category_id": "1001"},
        )
        self.assertEqual(200, confirm_response.status_code)
        body = confirm_response.json()
        self.assertEqual("1001", body["category_id"])
        self.assertFalse(body["need_manual_review"])
        self.assertGreaterEqual(body["confidence"], 100)

    def test_category_search_endpoint_returns_local_candidates(self) -> None:
        response = self.client.get("/api/categories/search?q=bottle")
        self.assertEqual(200, response.status_code)
        body = response.json()
        self.assertGreaterEqual(len(body["categories"]), 1)
        self.assertEqual("1001", body["categories"][0]["category_id"])

    def test_missing_analysis_returns_404(self) -> None:
        with Session(self.engine) as session:
            session.add(
                RawProduct(
                    source_platform="1688",
                    source_url="https://example.com/no-analysis",
                    raw_title="No analysis product",
                    raw_price=5.0,
                    status="collected",
                )
            )
            session.commit()

        response = self.client.post("/api/products/1/match-category")
        self.assertEqual(404, response.status_code)
        self.assertEqual("analysis_not_found", response.json()["error"]["code"])


if __name__ == "__main__":
    unittest.main()
