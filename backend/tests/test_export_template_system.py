import os
import tempfile
import unittest

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import CategoryMatch, ListingProduct, RawProduct, Sku
from app.services import ExportService
from app.core.errors import AppError


class ExportTemplateSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_can_generate_xlsx_and_save_export_job(self) -> None:
        export_dir = os.path.join(self.temp_dir.name, "exports")
        service = ExportService(export_dir=export_dir)

        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/1", raw_title="T")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id="CAT-001",
                title_cn="Title CN",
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
                    category_name="Water Bottles",
                    category_path="Home > Drinkware > Water Bottles",
                    confidence=98,
                    reason="test fixture",
                    need_manual_review=False,
                )
            )
            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-1", suggested_price=9.9))
            session.commit()

            job = service.export_listing_to_xlsx(
                session,
                listing_product_id=listing.id,
                platform="temu",
                template_key="default",
            )

            self.assertEqual("success", job.status)
            self.assertTrue(job.export_path)
            self.assertTrue(os.path.exists(job.export_path))

            wb = load_workbook(job.export_path)
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            values = [cell.value for cell in ws[2]]
            self.assertIn("Category ID", headers)
            self.assertIn("Product Title CN", headers)
            self.assertEqual("CAT-001", values[headers.index("Category ID")])
            self.assertEqual("Title CN", values[headers.index("Product Title CN")])

    def test_preview_returns_columns_sample_row_and_risk_fields(self) -> None:
        export_dir = os.path.join(self.temp_dir.name, "exports")
        service = ExportService(export_dir=export_dir)

        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/2", raw_title="T")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id="CAT-001",
                title_cn="Title CN",
                title_en=None,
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
                    category_name="Water Bottles",
                    category_path="Home > Drinkware > Water Bottles",
                    confidence=98,
                    reason="test fixture",
                    need_manual_review=False,
                )
            )
            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-1", suggested_price=9.9))
            session.commit()

            preview = service.preview_export_listing(
                session,
                listing_product_id=listing.id,
                platform="temu",
                template_key="default",
            )

            self.assertEqual(1, preview["product_count"])
            self.assertEqual(1, preview["sku_count"])
            self.assertIn("Category ID", preview["export_columns"])
            self.assertEqual("CAT-001", preview["sample_row"]["Category ID"])
            self.assertIn("Product Title EN", preview["risk_fields"])

    def test_missing_required_field_blocks_export_with_precise_issue(self) -> None:
        export_dir = os.path.join(self.temp_dir.name, "exports")
        service = ExportService(export_dir=export_dir)

        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/3", raw_title="T")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id=None,
                title_cn=None,
                status="ready",
            )
            session.add(listing)
            session.commit()
            session.refresh(listing)

            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id=None,
                    category_name="Unknown",
                    category_path="Unknown",
                    confidence=20,
                    reason="missing",
                    need_manual_review=True,
                )
            )
            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-MISSING", suggested_price=9.9))
            session.commit()

            with self.assertRaises(AppError) as ctx:
                service.export_listing_to_xlsx(
                    session,
                    listing_product_id=listing.id,
                    platform="temu",
                    template_key="default",
                )

            self.assertEqual("export_validation_failed", ctx.exception.code)
            issues = ctx.exception.details["issues"]
            self.assertGreaterEqual(len(issues), 1)
            self.assertEqual("Category ID", issues[0]["field_label"])
            self.assertEqual("SKU-MISSING", issues[0]["sku_code"])


if __name__ == "__main__":
    unittest.main()
