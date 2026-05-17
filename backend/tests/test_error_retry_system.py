import unittest

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import ExportJob
from app.services.export_service import ExportService
from app.services.task_service import TaskService


class ErrorRetrySystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_task_failure_keeps_app_error_message(self) -> None:
        service = TaskService()
        task = service.create_task(self.db, "export_excel", {"listing_product_id": 99})

        def handler(_: dict[str, int]) -> dict[str, str]:
            raise AppError(
                code="export_required_field_missing",
                message="required field missing: title_cn (listing.title_cn)",
                status_code=400,
            )

        task = service.execute_task(self.db, task.id, handler)
        self.assertEqual("failed", task.status)
        self.assertEqual("required field missing: title_cn (listing.title_cn)", task.error_message)

    def test_export_failure_records_error_message(self) -> None:
        service = ExportService(export_dir="./storage/test-exports")

        with self.assertRaises(AppError):
            service.export_listing_to_xlsx(
                self.db,
                listing_product_id=12345,
                platform="temu",
                template_key="default",
            )

        job = self.db.query(ExportJob).order_by(ExportJob.id.desc()).first()
        self.assertIsNotNone(job)
        self.assertEqual("failed", job.status)
        self.assertIn("listing_product 12345 not found", job.error_message or "")


if __name__ == "__main__":
    unittest.main()
