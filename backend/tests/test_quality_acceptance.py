import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.products import get_db
from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import MembershipPlan, User
from app.services import MembershipService
from app.services.image_grid_service import ImageGridService


FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "acceptance_raw_product.json"


class QualityAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage_dir = Path(self.temp_dir.name) / "images"
        self.storage_dir.mkdir(parents=True, exist_ok=True)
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

        from app.api import image_grid as image_grid_api  # noqa: PLC0415

        image_grid_api.service = ImageGridService(self.storage_dir)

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

    def test_acceptance_fixture_runs_end_to_end_mock_flow(self) -> None:
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        payload = {
            **fixture,
            "raw_images_json": json.dumps(fixture["raw_images_json"], ensure_ascii=False),
            "raw_skus_json": json.dumps(fixture["raw_skus_json"], ensure_ascii=False),
            "raw_attributes_json": json.dumps(fixture["raw_attributes_json"], ensure_ascii=False),
        }
        with Session(self.engine) as session:
            pro_plan = session.query(MembershipPlan).filter(MembershipPlan.plan_key == "pro").one()
            user = User(username="acceptance-pro", membership_plan_id=pro_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)
            user_id = user.id

        create_response = self.client.post("/api/products", json=payload)
        self.assertEqual(201, create_response.status_code)
        raw_product_id = create_response.json()["id"]

        analyze_response = self.client.post(f"/api/products/{raw_product_id}/analyze")
        self.assertEqual(201, analyze_response.status_code)
        self.assertIn("product_dna", analyze_response.json())

        match_response = self.client.post(f"/api/products/{raw_product_id}/match-category")
        self.assertEqual(201, match_response.status_code)
        self.assertTrue(match_response.json()["category_id"])

        fine_preview = self.client.get(f"/api/products/{raw_product_id}/fine-operation/preview?user_id={user_id}")
        self.assertEqual(200, fine_preview.status_code)
        self.assertGreater(len(fine_preview.json()["sku_preview"]), 0)

        fine_response = self.client.post(f"/api/products/{raw_product_id}/fine-operation?user_id={user_id}")
        self.assertEqual(201, fine_response.status_code)
        listing_id = fine_response.json()["listing_product_id"]

        grid_response = self.client.post(f"/api/listings/{listing_id}/image-grid?user_id={user_id}")
        self.assertEqual(201, grid_response.status_code)
        grid_id = grid_response.json()["id"]
        self.assertTrue(Path(grid_response.json()["image_path"]).exists())

        split_response = self.client.post(f"/api/image-grids/{grid_id}/split")
        self.assertEqual(200, split_response.status_code)
        self.assertEqual(4, len(split_response.json()["items"]))

        preview_response = self.client.post(
            "/api/export/preview",
            json={
                "listing_product_id": listing_id,
                "platform": "temu",
                "template_key": "default",
                "user_id": user_id,
            },
        )
        self.assertEqual(200, preview_response.status_code)
        self.assertIn("Category ID", preview_response.json()["export_columns"])

        export_response = self.client.post(
            "/api/export/jobs",
            json={
                "listing_product_id": listing_id,
                "platform": "temu",
                "template_key": "default",
                "user_id": user_id,
            },
        )
        self.assertEqual(201, export_response.status_code)
        self.assertEqual("success", export_response.json()["status"])
        self.assertTrue(Path(export_response.json()["export_path"]).exists())


if __name__ == "__main__":
    unittest.main()
