import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.products import get_db
from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import ImageGrid, ImageGridItem, ListingProduct, MembershipPlan, RawProduct, User
from app.services.image_grid_service import ImageGridService
from app.services import MembershipService


class ImageGridApiTests(unittest.TestCase):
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

    def _seed_listing(self) -> int:
        with Session(self.engine) as session:
            raw = RawProduct(
                source_platform="1688",
                source_url="https://example.com/product/9",
                raw_title="Grid test bottle",
                raw_price=10.0,
                status="collected",
            )
            session.add(raw)
            session.flush()
            listing = ListingProduct(
                raw_product_id=raw.id,
                mode="fine_operation",
                mutation_type="none",
                platform="temu",
                category_id="1001",
                title_cn="Grid test bottle 优化上架款",
                title_en="Grid test bottle Listing",
                description="grid test",
                selling_points_json="[]",
                package_list_json="[]",
                status="draft",
            )
            session.add(listing)
            session.commit()
            return listing.id

    def test_create_and_split_image_grid(self) -> None:
        listing_id = self._seed_listing()

        create_response = self.client.post(f"/api/listings/{listing_id}/image-grid")
        self.assertEqual(201, create_response.status_code)
        grid_body = create_response.json()
        grid_path = Path(grid_body["image_path"])
        self.assertTrue(grid_path.exists())
        self.assertEqual("single_product_carousel", grid_body["image_strategy"]["mode"])
        self.assertIn("no logo", grid_body["negative_prompt"])

        with Image.open(grid_path) as image:
            self.assertEqual((1024, 1024), image.size)

        split_response = self.client.post(f"/api/image-grids/{grid_body['id']}/split")
        self.assertEqual(200, split_response.status_code)
        split_body = split_response.json()
        self.assertEqual(4, len(split_body["items"]))
        self.assertEqual("main_image", split_body["items"][0]["usage"])

        assign_response = self.client.post(
            f"/api/image-grid-items/{split_body['items'][1]['id']}/assign",
            json={"usage": "sku_image", "assigned_listing_product_id": listing_id},
        )
        self.assertEqual(200, assign_response.status_code)
        self.assertEqual("sku_image", assign_response.json()["usage"])
        self.assertEqual(listing_id, assign_response.json()["assigned_listing_product_id"])

        with Session(self.engine) as session:
            grid_count = session.scalar(select(func.count()).select_from(ImageGrid))
            item_count = session.scalar(select(func.count()).select_from(ImageGridItem))
            self.assertEqual(1, grid_count)
            self.assertEqual(4, item_count)
            grid = session.query(ImageGrid).first()
            self.assertIn("single_product_carousel", grid.image_strategy_json or "")
            first_item = session.query(ImageGridItem).order_by(ImageGridItem.id.asc()).first()
            self.assertIsNotNone(first_item)
            with Image.open(first_item.image_path) as tile:
                self.assertEqual((512, 512), tile.size)

    def test_create_grid_supports_multi_mutation_mode(self) -> None:
        listing_id = self._seed_listing()
        response = self.client.post(
            f"/api/listings/{listing_id}/image-grid/plan",
            json={"mode": "multi_mutation_main_images"},
        )
        self.assertEqual(201, response.status_code)
        body = response.json()
        self.assertEqual("multi_mutation_main_images", body["image_strategy"]["mode"])
        self.assertEqual("mutation_main_a", body["image_strategy"]["grid_items"][0]["usage"])

    def test_missing_listing_returns_404(self) -> None:
        response = self.client.post("/api/listings/1/image-grid")
        self.assertEqual(404, response.status_code)

    def test_free_user_is_blocked_from_image_generation(self) -> None:
        listing_id = self._seed_listing()
        with Session(self.engine) as session:
            free_plan = session.query(MembershipPlan).filter(MembershipPlan.plan_key == "free").one()
            user = User(username="grid-free", membership_plan_id=free_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)
            user_id = user.id

        response = self.client.post(f"/api/listings/{listing_id}/image-grid?user_id={user_id}")
        self.assertEqual(403, response.status_code)
        self.assertEqual("usage_limit_exceeded", response.json()["error"]["code"])


if __name__ == "__main__":
    unittest.main()
