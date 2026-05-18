import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import AIGenerationLog, RawProduct


class ProductIntelligenceApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.db")
        self.database_url = f"sqlite:///{self.database_path}"
        self.engine = create_sqlite_engine(self.database_url)
        Base.metadata.create_all(self.engine)

        from app.api.products import get_db, service  # noqa: PLC0415

        self.app = create_app(
            db_engine=self.engine,
            session_factory=sessionmaker(bind=self.engine, autoflush=False, autocommit=False, future=True),
        )
        self.service = service
        self.original_provider = service.provider

        def override_get_db():
            session = Session(self.engine)
            try:
                yield session
            finally:
                session.close()

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)

        with Session(self.engine) as session:
            session.add(
                RawProduct(
                    source_platform="1688",
                    source_url="https://example.com/product/1",
                    raw_title="Blue travel bottle set",
                    raw_price=12.5,
                    raw_images_json=json.dumps(["img1.jpg", "img2.jpg"]),
                    raw_skus_json=json.dumps(
                        [{"color": "blue", "size": "L", "quantity": "2 pcs"}]
                    ),
                    raw_description="Portable bottle set for outdoor travel and gym use.",
                    raw_attributes_json=json.dumps({"material": "plastic"}),
                    page_screenshot_path="storage/raw/1.png",
                    status="collected",
                )
            )
            session.commit()

    def tearDown(self) -> None:
        self.service.provider = self.original_provider
        self.client.close()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_analyze_product_and_fetch_latest_analysis(self) -> None:
        analyze_response = self.client.post("/api/products/1/analyze")
        self.assertEqual(201, analyze_response.status_code)
        analyze_body = analyze_response.json()
        self.assertEqual(1, analyze_body["raw_product_id"])
        self.assertEqual("Blue travel bottle set", analyze_body["product_dna"]["product_identity"]["product_name"])
        self.assertIn("blue", analyze_body["product_dna"]["visual_attributes"]["colors"])
        self.assertIn("product_name", analyze_body["product_dna"]["field_evidence"])
        self.assertIn("target_users", analyze_body["product_dna"]["field_evidence"])
        self.assertIsInstance(analyze_body["product_dna"]["manual_review_fields"], list)

        get_response = self.client.get("/api/products/1/analysis")
        self.assertEqual(200, get_response.status_code)
        get_body = get_response.json()
        self.assertEqual(analyze_body["id"], get_body["id"])
        self.assertIn("travel", get_body["product_dna"]["category_keywords"])

    def test_get_missing_analysis_returns_404(self) -> None:
        response = self.client.get("/api/products/1/analysis")
        self.assertEqual(404, response.status_code)
        self.assertEqual("analysis_not_found", response.json()["error"]["code"])

    def test_recheck_and_confirm_field_flow(self) -> None:
        first_response = self.client.post("/api/products/1/analyze")
        self.assertEqual(201, first_response.status_code)
        first_id = first_response.json()["id"]

        recheck_response = self.client.post("/api/products/1/analysis/recheck")
        self.assertEqual(201, recheck_response.status_code)
        recheck_body = recheck_response.json()
        self.assertGreater(recheck_body["id"], first_id)

        confirm_response = self.client.post(
            "/api/products/1/analysis/confirm-field",
            json={
                "field_name": "colors",
                "value": ["blue"],
                "confidence": 1.0,
                "sources": ["manual_confirm"],
            },
        )
        self.assertEqual(200, confirm_response.status_code)
        confirm_body = confirm_response.json()
        self.assertEqual(["blue"], confirm_body["product_dna"]["visual_attributes"]["colors"])
        self.assertEqual(["blue"], confirm_body["product_dna"]["field_evidence"]["colors"]["value"])

    def test_detects_color_conflict_and_can_clear_it_by_confirmation(self) -> None:
        with Session(self.engine) as session:
            raw = session.get(RawProduct, 1)
            raw.raw_title = "Black travel bottle"
            raw.raw_skus_json = json.dumps([{"color": "white", "size": "L", "quantity": "2 pcs"}])
            session.commit()

        analyze_response = self.client.post("/api/products/1/analyze")
        self.assertEqual(201, analyze_response.status_code)
        analyze_body = analyze_response.json()
        self.assertEqual("colors", analyze_body["product_dna"]["conflicts"][0]["field"])
        self.assertIn("colors", analyze_body["product_dna"]["manual_review_fields"])

        confirm_response = self.client.post(
            "/api/products/1/analysis/confirm-field",
            json={
                "field_name": "colors",
                "value": ["black"],
                "confidence": 1.0,
                "sources": ["manual_confirm"],
            },
        )
        self.assertEqual(200, confirm_response.status_code)
        confirm_body = confirm_response.json()
        self.assertEqual([], confirm_body["product_dna"]["conflicts"])
        self.assertNotIn("colors", confirm_body["product_dna"]["manual_review_fields"])

    def test_analyze_failure_returns_unified_error_and_logs_ai_failure(self) -> None:
        class FailingProvider:
            def generate_text(self, prompt: str, context: dict[str, object] | None = None) -> dict[str, object]:
                raise RuntimeError("mock provider unavailable")

        self.service.provider = FailingProvider()

        response = self.client.post("/api/products/1/analyze")
        self.assertEqual(502, response.status_code)
        body = response.json()
        self.assertEqual("ai_generation_failed", body["error"]["code"])
        self.assertEqual("product analysis generation failed", body["error"]["message"])

        with Session(self.engine) as session:
            log = session.query(AIGenerationLog).order_by(AIGenerationLog.id.desc()).first()
            self.assertIsNotNone(log)
            self.assertEqual("product_analyze", log.scene)
            self.assertEqual("error", log.status)
            self.assertEqual("mock provider unavailable", log.error_message)


if __name__ == "__main__":
    unittest.main()
