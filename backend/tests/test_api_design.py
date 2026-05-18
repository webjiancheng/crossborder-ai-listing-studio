import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.api.products import get_db
from app.db import Base
from app.db.session import create_sqlite_engine
from app.main import create_app
from app.models.database import CategoryMatch, ListingProduct, MembershipPlan, ProductImage, RawProduct, Sku, UsageRecord, User
from app.services import MembershipService


class ApiDesignTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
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

    def test_openapi_exposes_required_api_paths(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(200, response.status_code)
        paths = response.json()["paths"]
        for expected in [
            "/api/products",
            "/api/products/{raw_product_id}",
            "/api/products/{raw_product_id}/analyze",
            "/api/products/{raw_product_id}/analysis",
            "/api/products/{raw_product_id}/analysis/recheck",
            "/api/products/{raw_product_id}/analysis/confirm-field",
            "/api/products/{raw_product_id}/match-category",
            "/api/products/{raw_product_id}/category-candidates",
            "/api/products/{raw_product_id}/confirm-category",
            "/api/products/{raw_product_id}/fine-operation/preview",
            "/api/products/{raw_product_id}/fine-operation",
            "/api/products/{raw_product_id}/mutation-candidates",
            "/api/products/{raw_product_id}/mutation-candidates/preview",
            "/api/mutation-candidates/{candidate_id}/select",
            "/api/mutations/generate-selected",
            "/api/listings/{listing_id}/image-grid",
            "/api/listings/{listing_id}/image-grid/plan",
            "/api/image-grids/{grid_id}/split",
            "/api/image-grid-items/{item_id}/assign",
            "/api/listings/{listing_id}/images",
            "/api/categories/search",
            "/api/model-providers",
            "/api/model-providers/test",
            "/api/prompts",
            "/api/membership/current",
            "/api/usage/today",
            "/api/export-field-configs",
            "/api/export/preview",
            "/api/export/jobs",
        ]:
            with self.subTest(path=expected):
                self.assertIn(expected, paths)

    def test_products_crud_skeleton_endpoints(self) -> None:
        create_response = self.client.post(
            "/api/products",
            json={
                "source_platform": "1688",
                "source_url": "https://example.com/p/10",
                "raw_title": "Travel bottle",
                "raw_price": 10.5,
                "status": "collected",
            },
        )
        self.assertEqual(201, create_response.status_code)
        created = create_response.json()

        list_response = self.client.get("/api/products")
        self.assertEqual(200, list_response.status_code)
        self.assertEqual(1, len(list_response.json()))

        get_response = self.client.get(f"/api/products/{created['id']}")
        self.assertEqual(200, get_response.status_code)
        self.assertEqual("Travel bottle", get_response.json()["raw_title"])

    def test_extension_sync_and_delete_raw_product(self) -> None:
        screenshot_response = self.client.post(
            "/sync/screenshot",
            json={
                "productId": "TEMU-1001",
                "dataUrl": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9WnSUs8AAAAASUVORK5CYII=",
            },
        )
        self.assertEqual(201, screenshot_response.status_code)
        screenshot_url = screenshot_response.json()["url"]
        self.assertTrue(screenshot_url.startswith("/storage/screenshots/TEMU-1001"))

        create_response = self.client.post(
            "/api/raw-products",
            json={
                "platform": "Temu",
                "url": "https://example.com/products/1001",
                "title": "Sync bottle",
                "price": "19.80",
                "platformSku": "TEMU-1001",
                "skuImages": ["https://img.example.com/sku-1.png", "https://img.example.com/sku-2.png"],
                "mainImages": ["https://img.example.com/main-1.png"],
                "detailImages": ["https://img.example.com/detail-1.png"],
                "collector": "tester",
                "screenshot": screenshot_url,
            },
        )
        self.assertEqual(201, create_response.status_code)
        created = create_response.json()
        self.assertTrue(created["ok"])

        list_response = self.client.get("/api/raw-products")
        self.assertEqual(200, list_response.status_code)
        self.assertEqual(1, len(list_response.json()))
        self.assertEqual("Sync bottle", list_response.json()[0]["raw_title"])

        delete_response = self.client.delete(f"/api/raw-products/{created['id']}")
        self.assertEqual(204, delete_response.status_code)

        second_list_response = self.client.get("/api/raw-products")
        self.assertEqual(200, second_list_response.status_code)
        self.assertEqual([], second_list_response.json())

    def test_meta_endpoints_return_mock_or_db_backed_payloads(self) -> None:
        with Session(self.engine) as session:
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            pro_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "pro")).scalar_one()
            user = User(username="api-user", membership_plan_id=free_plan.id, status="active")
            export_user = User(username="api-export", membership_plan_id=pro_plan.id, status="active")
            session.add_all([user, export_user])
            session.commit()
            session.refresh(user)
            session.refresh(export_user)

            session.add(
                UsageRecord(
                    user_id=user.id,
                    usage_type="text_ai_call",
                    usage_amount=3,
                    related_resource_type="task",
                    related_resource_id=1,
                )
            )

            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/20", raw_title="Desk light")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id="CAT-001",
                title_cn="Desk light",
                status="ready",
            )
            session.add(listing)
            session.commit()
            session.refresh(listing)

            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-1", suggested_price=12.5))
            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id="CAT-001",
                    category_name="Desk Lamps",
                    category_path="Home > Lamps",
                    confidence=97,
                    reason="fixture",
                    need_manual_review=False,
                )
            )
            session.add(
                ProductImage(
                    listing_product_id=listing.id,
                    image_type="main",
                    image_path="storage/images/demo.png",
                    source_type="mock",
                    prompt="demo prompt",
                    model_provider="mock",
                    selected=True,
                )
            )
            session.commit()
            user_id = user.id
            export_user_id = export_user.id
            listing_id = listing.id

        providers_response = self.client.get("/api/model-providers")
        self.assertEqual(200, providers_response.status_code)
        self.assertGreaterEqual(len(providers_response.json()), 1)
        self.assertIn("api_key_masked", providers_response.json()[0])

        create_provider_response = self.client.post(
            "/api/model-providers",
            json={
                "provider_key": "custom-openai",
                "provider_name": "Custom OpenAI Compatible",
                "provider_type": "text_model",
                "base_url": "http://localhost:11434/v1",
                "api_key": "sk-demo-secret-1234",
                "model_name": "llama3.1",
                "config_json": "{\"temperature\":0.2}",
                "is_free": True,
                "is_local": True,
                "supports_text": True,
                "supports_vision": False,
                "supports_image": False,
                "supports_embedding": False,
                "is_enabled": True,
            },
        )
        self.assertEqual(201, create_provider_response.status_code)
        self.assertEqual("sk-***1234", create_provider_response.json()["api_key_masked"])

        provider_test_response = self.client.post(
            "/api/model-providers/test",
            json={
                "provider_key": "mock",
                "task_type": "fine_operation",
                "prompt": "ping",
                "context": {"raw_title": "Desk light", "api_key": "sk-should-not-leak"},
                "savings_mode": True,
            },
        )
        self.assertEqual(200, provider_test_response.status_code)
        self.assertTrue(provider_test_response.json()["success"])
        self.assertEqual("mock", provider_test_response.json()["resolved_provider_key"])

        prompts_response = self.client.get("/api/prompts")
        self.assertEqual(200, prompts_response.status_code)
        self.assertEqual(22, len(prompts_response.json()))

        export_field_response = self.client.get("/api/export-field-configs?platform=temu&template_code=non_apparel")
        self.assertEqual(200, export_field_response.status_code)
        self.assertGreaterEqual(len(export_field_response.json()["fields"]), 4)

        membership_response = self.client.get(f"/api/membership/current?user_id={user_id}")
        self.assertEqual(200, membership_response.status_code)
        self.assertEqual("free", membership_response.json()["plan_key"])

        usage_response = self.client.get(f"/api/usage/today?user_id={user_id}")
        self.assertEqual(200, usage_response.status_code)
        self.assertEqual(3.0, usage_response.json()["usage"]["text_ai_call"])

        images_response = self.client.get(f"/api/listings/{listing_id}/images")
        self.assertEqual(200, images_response.status_code)
        self.assertEqual(1, len(images_response.json()))

        preview_response = self.client.post(
            "/api/export/preview",
            json={
                "listing_product_id": listing_id,
                "platform": "temu",
                "template_key": "default",
                "settings": {"origin_place": "CN"},
                "custom": {"operator": "demo"},
            },
        )
        self.assertEqual(200, preview_response.status_code)
        self.assertEqual(1, preview_response.json()["product_count"])
        self.assertIn("Category ID", preview_response.json()["export_columns"])

        export_response = self.client.post(
            "/api/export/jobs",
            json={
                "listing_product_id": listing_id,
                "platform": "temu",
                "template_key": "default",
                "user_id": export_user_id,
            },
        )
        self.assertEqual(201, export_response.status_code)
        self.assertEqual("success", export_response.json()["status"])

    def test_free_user_export_preview_is_blocked_when_membership_guard_enabled(self) -> None:
        with Session(self.engine) as session:
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            user = User(username="free-export", membership_plan_id=free_plan.id, status="active")
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/30", raw_title="Desk light")
            session.add_all([user, raw])
            session.commit()
            session.refresh(user)
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id="CAT-001",
                title_cn="Desk light",
                status="ready",
            )
            session.add(listing)
            session.commit()
            session.refresh(listing)

            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id="CAT-001",
                    category_name="Desk Lamps",
                    category_path="Home > Lamps",
                    confidence=97,
                    reason="fixture",
                    need_manual_review=False,
                )
            )
            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-1", suggested_price=12.5))
            session.commit()
            user_id = user.id
            listing_id = listing.id

        response = self.client.post(
            "/api/export/preview",
            json={
                "listing_product_id": listing_id,
                "platform": "temu",
                "template_key": "default",
                "user_id": user_id,
            },
        )
        self.assertEqual(403, response.status_code)
        self.assertEqual("membership_feature_blocked", response.json()["error"]["code"])


if __name__ == "__main__":
    unittest.main()
