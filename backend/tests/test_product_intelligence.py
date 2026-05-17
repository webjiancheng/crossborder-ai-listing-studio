import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import RawProduct


class ProductIntelligenceApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.db")
        self.database_url = f"sqlite:///{self.database_path}"
        self.engine = create_sqlite_engine(self.database_url)
        Base.metadata.create_all(self.engine)

        from app.api.products import get_db, router, service  # noqa: PLC0415

        self.app = create_app()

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

        get_response = self.client.get("/api/products/1/analysis")
        self.assertEqual(200, get_response.status_code)
        get_body = get_response.json()
        self.assertEqual(analyze_body["id"], get_body["id"])
        self.assertIn("travel", get_body["product_dna"]["category_keywords"])

    def test_get_missing_analysis_returns_404(self) -> None:
        response = self.client.get("/api/products/1/analysis")
        self.assertEqual(404, response.status_code)


if __name__ == "__main__":
    unittest.main()
