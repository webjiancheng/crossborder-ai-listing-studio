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
from app.models.database import CategoryMatch, ListingProduct, ProductAnalysis, ProductImage, RawProduct, Sku


class FineOperationApiTests(unittest.TestCase):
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

    def _seed_ready_product(self) -> int:
        with Session(self.engine) as session:
            raw = RawProduct(
                source_platform="1688",
                source_url="https://example.com/product/6",
                raw_title="Portable water bottle for gym travel",
                raw_price=10.0,
                raw_skus_json=json.dumps([{"quantity": "1 pc"}, {"quantity": "2 pcs"}]),
                raw_description="Portable sports bottle",
                status="collected",
            )
            session.add(raw)
            session.flush()
            session.add(
                ProductAnalysis(
                    raw_product_id=raw.id,
                    product_dna_json=json.dumps(
                        {
                            "product_identity": {
                                "product_name": "Portable water bottle",
                                "product_type": "bottle",
                                "main_usage": "travel",
                            },
                            "visual_attributes": {
                                "shape": "",
                                "colors": ["blue"],
                                "material_guess": [],
                                "visible_quantity": "",
                                "scene": [],
                            },
                            "text_attributes": {
                                "raw_keywords": ["bottle", "travel", "gym", "water"],
                                "function_words": ["travel", "water"],
                                "scene_words": [],
                                "material_words": [],
                            },
                            "sku_attributes": {
                                "colors": ["blue"],
                                "sizes": [],
                                "quantity_options": ["1 pc", "2 pcs"],
                                "style_options": [],
                            },
                            "category_keywords": ["bottle", "travel", "gym", "water"],
                            "title_facts": ["Portable water bottle for gym travel"],
                            "image_prompt_facts": [],
                            "sku_facts": [],
                            "risk_flags": [],
                            "confidence_scores": {"title": 0.9},
                            "evidence_sources": {"title": "Portable water bottle for gym travel"},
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
            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id="1001",
                    category_name="Water Bottles",
                    category_path="Home & Kitchen > Drinkware > Water Bottles",
                    candidate_categories_json="[]",
                    confidence=90,
                    reason="matched bottle keywords",
                    need_manual_review=False,
                )
            )
            session.commit()
            return raw.id

    def test_fine_operation_creates_listing_skus_and_image_prompt(self) -> None:
        raw_product_id = self._seed_ready_product()

        preview_response = self.client.get(f"/api/products/{raw_product_id}/fine-operation/preview")
        self.assertEqual(200, preview_response.status_code)
        preview_body = preview_response.json()
        self.assertEqual("rewrite", preview_body["operation_plan"]["title_action"])
        self.assertEqual(3, len(preview_body["title_candidates"]["title_cn_candidates"]))
        self.assertEqual(2, len(preview_body["sku_preview"]))
        self.assertGreater(preview_body["estimated_api_cost"], 0)

        response = self.client.post(f"/api/products/{raw_product_id}/fine-operation")
        self.assertEqual(201, response.status_code)
        body = response.json()
        self.assertEqual("fine_operation", body["mode"])
        self.assertEqual("1001", body["category_id"])
        self.assertIn("Portable water bottle", body["title_en"])
        self.assertEqual("rewrite", body["operation_plan"]["title_action"])
        self.assertEqual(3, len(body["title_candidates"]["title_en_candidates"]))
        self.assertEqual(2, len(body["sku_preview"]))
        self.assertIn("four-grid", body["image_strategy"]["four_grid_prompt"].lower())

        with Session(self.engine) as session:
            listing_count = session.scalar(select(func.count()).select_from(ListingProduct))
            sku_count = session.scalar(select(func.count()).select_from(Sku))
            image_count = session.scalar(select(func.count()).select_from(ProductImage))
            self.assertEqual(1, listing_count)
            self.assertEqual(2, sku_count)
            self.assertGreaterEqual(image_count, 4)
            listing = session.query(ListingProduct).first()
            self.assertEqual("bottle", listing.main_keyword)
            self.assertIn("travel", listing.seo_keywords_json or "")
            prompt = session.query(ProductImage).filter(ProductImage.image_type == "main").first()
            self.assertIsNotNone(prompt)

    def test_missing_category_match_returns_404(self) -> None:
        with Session(self.engine) as session:
            raw = RawProduct(
                source_platform="1688",
                source_url="https://example.com/no-category",
                raw_title="Missing category product",
                raw_price=10.0,
                status="collected",
            )
            session.add(raw)
            session.flush()
            session.add(
                ProductAnalysis(
                    raw_product_id=raw.id,
                    product_dna_json=json.dumps(
                        {
                            "product_identity": {"product_name": "Missing category product", "product_type": "product", "main_usage": "general"},
                            "visual_attributes": {"shape": "", "colors": [], "material_guess": [], "visible_quantity": "", "scene": []},
                            "text_attributes": {"raw_keywords": ["product"], "function_words": [], "scene_words": [], "material_words": []},
                            "sku_attributes": {"colors": [], "sizes": [], "quantity_options": [], "style_options": []},
                            "category_keywords": ["product"],
                            "title_facts": ["Missing category product"],
                            "image_prompt_facts": [],
                            "sku_facts": [],
                            "risk_flags": [],
                            "confidence_scores": {},
                            "evidence_sources": {},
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
            raw_id = raw.id

        response = self.client.post(f"/api/products/{raw_id}/fine-operation")
        self.assertEqual(404, response.status_code)
        self.assertEqual("category_match_not_found", response.json()["error"]["code"])


if __name__ == "__main__":
    unittest.main()
