import os
import tempfile
import unittest
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import AIGenerationLog, ModelProvider
from app.providers import ModelRouter, OPENROUTER_FREE_MODELS
from app.providers.base_model_provider import BaseModelProvider


class FailingTextProvider(BaseModelProvider):
    provider_key = "broken"
    supported_model_types = ("text_model",)

    def generate(self, model_type, task_type, prompt, context=None):
        raise RuntimeError("provider offline")


class ModelProviderSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.router = ModelRouter()

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_router_resolves_task_types(self) -> None:
        self.assertEqual("vision_model", self.router.resolve_model_type("product_dna"))
        self.assertEqual("embedding_model", self.router.resolve_model_type("category_match"))
        self.assertEqual("image_model", self.router.resolve_model_type("four_grid_prompt"))
        self.assertEqual("text_model", self.router.resolve_model_type("unknown_task"))

    def test_router_runs_mock_provider_and_logs(self) -> None:
        with Session(self.engine) as session:
            result = self.router.run_task(
                db=session,
                task_type="fine_operation",
                prompt="Generate optimized listing",
                context={"raw_title": "Portable bottle", "raw_description": "Travel bottle"},
                provider_key="mock",
            )
            self.assertIn("product_identity", result)
            provider_count = session.scalar(select(func.count()).select_from(ModelProvider))
            log_count = session.scalar(select(func.count()).select_from(AIGenerationLog))
            self.assertEqual(1, provider_count)
            self.assertEqual(1, log_count)
            log = session.query(AIGenerationLog).order_by(AIGenerationLog.id.desc()).first()
            self.assertEqual("fine_operation", log.scene)
            self.assertEqual("success", log.status)

    def test_router_supports_image_and_embedding_mock_paths(self) -> None:
        with Session(self.engine) as session:
            image_result = self.router.run_task(
                db=session,
                task_type="four_grid_prompt",
                prompt="Create grid image",
                context={"image_style": "clean"},
                provider_key="mock",
            )
            embedding_result = self.router.run_task(
                db=session,
                task_type="category_match",
                prompt="rank categories",
                context={"text": "water bottle"},
                provider_key="mock",
            )
            self.assertEqual("mock", image_result["provider"])
            self.assertEqual("mock", embedding_result["provider"])
            self.assertIn("embedding", embedding_result)

    def test_savings_mode_prefers_local_and_free_provider(self) -> None:
        with Session(self.engine) as session:
            provider_key = self.router.choose_provider_key("category_match")
            result = self.router.run_task(
                db=session,
                task_type="category_match",
                prompt="rank categories",
                context={"text": "water bottle"},
            )
            provider = session.query(ModelProvider).order_by(ModelProvider.id.desc()).first()
            self.assertEqual("ollama", provider_key)
            self.assertEqual("ollama", result["provider"])
            self.assertTrue(provider.is_free)
            self.assertTrue(provider.is_local)
            self.assertTrue(provider.supports_embedding)

    def test_provider_chain_supports_fallback_order(self) -> None:
        chain = self.router.get_provider_chain("fine_operation", preferred_provider_key="openrouter")
        self.assertEqual("openrouter", chain[0])
        self.assertIn("ollama", chain)
        self.assertIn("mock", chain)

    def test_router_falls_back_after_provider_failure(self) -> None:
        router = ModelRouter(
            providers={
                "broken": FailingTextProvider(),
                "mock": self.router.get_provider("mock"),
            }
        )
        with Session(self.engine) as session:
            result = router.run_task(
                db=session,
                task_type="fine_operation",
                prompt="Generate optimized listing",
                context={"raw_title": "Portable bottle"},
                provider_key="broken",
            )
            self.assertEqual("mock", result["provider"])
            self.assertTrue(result["fallback_used"])
            logs = session.query(AIGenerationLog).order_by(AIGenerationLog.id.asc()).all()
            self.assertEqual(2, len(logs))
            self.assertEqual("error", logs[0].status)
            self.assertEqual("success", logs[1].status)

    def test_test_provider_masks_api_keys_in_logs(self) -> None:
        with Session(self.engine) as session:
            result = self.router.test_provider(
                session,
                provider_key="mock",
                task_type="fine_operation",
                prompt="Generate optimized listing",
                context={
                    "raw_title": "Portable bottle",
                    "api_key": "sk-demo-should-hide",
                    "nested": {"authorization": "Bearer top-secret"},
                },
                savings_mode=True,
            )
            self.assertTrue(result["success"])
            log = session.query(AIGenerationLog).order_by(AIGenerationLog.id.desc()).first()
            request_payload = json.loads(log.request_payload_json)
            self.assertEqual("***masked***", request_payload["context"]["api_key"])
            self.assertEqual("***masked***", request_payload["context"]["nested"]["authorization"])
            self.assertNotIn("sk-demo-should-hide", log.request_payload_json)

    def test_mock_openrouter_free_models_available(self) -> None:
        self.assertGreaterEqual(len(OPENROUTER_FREE_MODELS), 1)
        self.assertIn("model_id", OPENROUTER_FREE_MODELS[0])


if __name__ == "__main__":
    unittest.main()
