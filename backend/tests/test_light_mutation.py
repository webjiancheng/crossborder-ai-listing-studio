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
from app.models.database import ListingProduct, MembershipPlan, MutationCandidate, ProductAnalysis, CategoryMatch, RawProduct, User
from app.services import MembershipService


class LightMutationApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.db")
        self.engine = create_sqlite_engine(f"sqlite:///{self.database_path}")
        Base.metadata.create_all(self.engine)
        self.membership = MembershipService()
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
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
                source_url="https://example.com/product/7",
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
            session.add(
                ListingProduct(
                    raw_product_id=raw.id,
                    mode="fine_operation",
                    mutation_type="none",
                    platform="temu",
                    category_id="1001",
                    title_cn="Portable Water Bottle Core Travel Edition",
                    title_en="Portable Water Bottle Travel Edition",
                    description="base listing",
                    selling_points_json="[]",
                    package_list_json="[]",
                    status="draft",
                )
            )
            session.commit()
            return raw.id

    def test_create_select_and_generate_mutations(self) -> None:
        raw_product_id = self._seed_ready_product()

        create_response = self.client.post(f"/api/products/{raw_product_id}/mutation-candidates")
        self.assertEqual(201, create_response.status_code)
        candidates = create_response.json()
        self.assertEqual(4, len(candidates))
        self.assertEqual("pending", candidates[0]["status"])
        self.assertFalse(candidates[0]["selected"])
        self.assertIn("changed_fields", candidates[0]["preview"])
        self.assertIn("image_reuse_hint", candidates[0]["preview"])

        preview_response = self.client.get(f"/api/products/{raw_product_id}/mutation-candidates/preview")
        self.assertEqual(200, preview_response.status_code)
        preview_body = preview_response.json()
        self.assertEqual(4, preview_body["total_candidates"])
        self.assertGreater(preview_body["estimated_text_cost"], 0)

        select_response = self.client.post(f"/api/mutation-candidates/{candidates[0]['id']}/select")
        self.assertEqual(200, select_response.status_code)
        self.assertEqual("selected", select_response.json()["status"])
        self.assertTrue(select_response.json()["selected"])

        generate_response = self.client.post("/api/mutations/generate-selected")
        self.assertEqual(200, generate_response.status_code)
        body = generate_response.json()
        self.assertEqual(1, body["generated_count"])
        self.assertEqual(candidates[0]["id"], body["listings"][0]["mutation_candidate_id"])
        self.assertIsNotNone(body["listings"][0]["parent_listing_id"])

        with Session(self.engine) as session:
            candidate_status = session.get(MutationCandidate, candidates[0]["id"])
            listing_count = session.scalar(select(func.count()).select_from(ListingProduct))
            generated_listing = session.get(ListingProduct, body["listings"][0]["listing_product_id"])
            self.assertEqual("generated", candidate_status.status)
            self.assertEqual(2, listing_count)
            self.assertIsNotNone(generated_listing.parent_listing_id)

    def test_missing_context_returns_404(self) -> None:
        response = self.client.post("/api/products/1/mutation-candidates")
        self.assertEqual(404, response.status_code)
        self.assertEqual("product_not_found", response.json()["error"]["code"])

    def test_generate_selected_without_selection_returns_empty(self) -> None:
        self._seed_ready_product()
        self.client.post("/api/products/1/mutation-candidates")
        response = self.client.post("/api/mutations/generate-selected")
        self.assertEqual(200, response.status_code)
        self.assertEqual(0, response.json()["generated_count"])

    def test_free_user_is_blocked_from_light_mutation(self) -> None:
        raw_product_id = self._seed_ready_product()
        with Session(self.engine) as session:
            free_plan = session.query(MembershipPlan).filter(MembershipPlan.plan_key == "free").one()
            user = User(username="light-free", membership_plan_id=free_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)
            user_id = user.id

        response = self.client.post(f"/api/products/{raw_product_id}/mutation-candidates?user_id={user_id}")
        self.assertEqual(403, response.status_code)
        self.assertEqual("membership_feature_blocked", response.json()["error"]["code"])


if __name__ == "__main__":
    unittest.main()
