import os
import tempfile
import unittest

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import ListingProduct, RawProduct, Sku
from app.services import ExportService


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
                title_cn="标题",
                status="ready",
            )
            session.add(listing)
            session.commit()
            session.refresh(listing)

            sku = Sku(listing_product_id=listing.id, sku_code="SKU-1", suggested_price=9.9)
            session.add(sku)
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
            self.assertIn("category_id", headers)
            self.assertIn("title_cn", headers)
            self.assertEqual("CAT-001", values[headers.index("category_id")])
            self.assertEqual("标题", values[headers.index("title_cn")])


if __name__ == "__main__":
    unittest.main()
