import json
import unittest

from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import CacheEntry, Task
from app.services.cache_service import CacheService
from app.services.task_service import TaskService


class TaskQueueCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.task_service = TaskService()
        self.cache_service = CacheService()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_task_success_status_flow(self) -> None:
        task = self.task_service.create_task(
            self.db,
            "product_analyze",
            {"raw_product_id": 1},
            dedupe_key="product:1",
        )

        executed_payloads: list[dict[str, int]] = []

        def handler(payload: dict[str, int]) -> dict[str, str]:
            executed_payloads.append(payload)
            return {"status": "done"}

        task = self.task_service.execute_task(self.db, task.id, handler)

        self.assertEqual("success", task.status)
        self.assertEqual(0, task.retry_count)
        self.assertEqual([{"raw_product_id": 1}], executed_payloads)
        self.assertEqual({"status": "done"}, json.loads(task.result_json or "{}"))

    def test_task_failed_then_retry_to_success(self) -> None:
        task = self.task_service.create_task(self.db, "export_excel", {"listing_product_id": 9})

        def failing_handler(payload: dict[str, int]) -> dict[str, int]:
            raise RuntimeError(f"failed for listing {payload['listing_product_id']}")

        task = self.task_service.execute_task(self.db, task.id, failing_handler)
        self.assertEqual("failed", task.status)
        self.assertIn("failed for listing 9", task.error_message or "")

        def success_handler(payload: dict[str, int]) -> dict[str, int]:
            return {"exported_listing_product_id": payload["listing_product_id"]}

        task = self.task_service.retry_task(self.db, task.id, success_handler)
        self.assertEqual("success", task.status)
        self.assertEqual(1, task.retry_count)
        self.assertEqual(
            {"exported_listing_product_id": 9},
            json.loads(task.result_json or "{}"),
        )

    def test_cache_get_or_set_deduplicates_entries(self) -> None:
        producer_calls: list[str] = []

        def producer() -> dict[str, object]:
            producer_calls.append("called")
            return {"product_name": "Travel Bottle Set", "colors": ["blue"]}

        first_value, first_hit = self.cache_service.get_or_set(
            self.db,
            "ProductDNA",
            "raw_product:1",
            producer,
        )
        second_value, second_hit = self.cache_service.get_or_set(
            self.db,
            "ProductDNA",
            "raw_product:1",
            producer,
        )

        self.assertFalse(first_hit)
        self.assertTrue(second_hit)
        self.assertEqual(first_value, second_value)
        self.assertEqual(["called"], producer_calls)

        task_rows = self.db.query(Task).count()
        cache_rows = self.db.query(CacheEntry).count()
        self.assertEqual(0, task_rows)
        self.assertEqual(1, cache_rows)


if __name__ == "__main__":
    unittest.main()
