import json
import os
import tempfile
import unittest

from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import Category, CategoryMatch, PackageItem, ProductAnalysis, RawProduct
from app.services import CategoryMatchingService, TemplateImportService


class TemplateImportServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.db")
        self.template_path = os.path.join(self.temp_dir.name, "template.xlsx")
        self.engine = create_sqlite_engine(f"sqlite:///{self.database_path}")
        Base.metadata.create_all(self.engine)
        self.service = TemplateImportService()

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def _create_template_workbook(self) -> None:
        workbook = Workbook()
        sheet1 = workbook.active
        sheet1.title = "Sheet1"
        sheet1["A1"] = "placeholder"

        category_sheet = workbook.create_sheet("类目ID")
        category_sheet.append(["类目ID", "类目树"])
        category_sheet.append(["4", "CD和黑胶唱片>电子音乐、DJ舞曲>氛围音乐"])
        category_sheet.append(["9", "厨房用品>厨房小工具>空气炸锅配件"])

        package_sheet = workbook.create_sheet("包装清单")
        package_sheet.append(["Vid", "单位", "名称"])
        package_sheet.append(["222143", "件", "按摩仪"])
        package_sheet.append(["222158", "件", "宠物配饰"])
        workbook.save(self.template_path)

    def _insert_raw_product_with_analysis(self, session: Session, title: str, category_keywords: list[str]) -> int:
        raw_product = RawProduct(
            source_platform="1688",
            source_url="https://example.com/product/1",
            raw_title=title,
            raw_price=12.5,
            raw_skus_json=json.dumps([{"quantity": "1 pc"}], ensure_ascii=False),
            raw_description=title,
            status="collected",
        )
        session.add(raw_product)
        session.flush()
        session.add(
            ProductAnalysis(
                raw_product_id=raw_product.id,
                product_dna_json=json.dumps(
                    {
                        "product_identity": {
                            "product_name": title,
                            "product_type": category_keywords[0],
                            "main_usage": category_keywords[0],
                        },
                        "visual_attributes": {"shape": "", "colors": [], "material_guess": [], "visible_quantity": "", "scene": []},
                        "text_attributes": {
                            "raw_keywords": category_keywords,
                            "function_words": category_keywords,
                            "scene_words": [],
                            "material_words": [],
                        },
                        "sku_attributes": {"colors": [], "sizes": [], "quantity_options": [], "style_options": []},
                        "category_keywords": category_keywords,
                        "title_facts": [title],
                        "image_prompt_facts": [],
                        "sku_facts": [],
                        "risk_flags": [],
                        "confidence_scores": {"title": 0.9},
                        "evidence_sources": {"title": title},
                    },
                    ensure_ascii=False,
                ),
                visual_attributes_json="{}",
                text_attributes_json="{}",
                sku_attributes_json="{}",
                confidence_scores_json="{}",
                evidence_sources_json="{}",
                risk_flags_json="[]",
            )
        )
        session.commit()
        return raw_product.id

    def test_import_template_creates_categories_and_package_items(self) -> None:
        self._create_template_workbook()

        with Session(self.engine) as session:
            result = self.service.import_template(session, self.template_path, platform="temu", template_code="non_apparel")

            self.assertEqual({"categories": 2, "package_items": 2}, result)
            self.assertEqual(2, session.scalar(select(func.count()).select_from(Category)))
            self.assertEqual(2, session.scalar(select(func.count()).select_from(PackageItem)))

            category = session.query(Category).filter(Category.category_id == "9").one()
            self.assertEqual("temu", category.platform)
            self.assertEqual("non_apparel", category.template_code)
            self.assertEqual("厨房用品", category.level_1)
            self.assertEqual("厨房小工具", category.level_2)
            self.assertEqual("空气炸锅配件", category.level_3)
            self.assertEqual("空气炸锅配件", category.category_name)
            self.assertTrue(category.enabled)

            package_item = session.query(PackageItem).filter(PackageItem.vid == "222158").one()
            self.assertEqual("件", package_item.unit)
            self.assertEqual("宠物配饰", package_item.name)
            self.assertTrue(package_item.enabled)

    def test_search_package_items_supports_name_queries(self) -> None:
        self._create_template_workbook()

        with Session(self.engine) as session:
            self.service.import_template(session, self.template_path)
            result = self.service.search_package_items(session, query="宠物", platform="temu", template_code="non_apparel")

            self.assertEqual(1, len(result))
            self.assertEqual("222158", result[0].vid)

    def test_imported_categories_are_used_without_mock_backfill(self) -> None:
        self._create_template_workbook()

        with Session(self.engine) as session:
            self.service.import_template(session, self.template_path)
            raw_product_id = self._insert_raw_product_with_analysis(
                session,
                title="空气炸锅硅胶配件",
                category_keywords=["空气炸锅", "配件", "厨房"],
            )
            response = CategoryMatchingService().match_category(session, raw_product_id=raw_product_id, platform="temu")

            self.assertEqual("9", response.category_id)
            self.assertEqual(2, session.scalar(select(func.count()).select_from(Category)))
            saved_match = session.query(CategoryMatch).filter(CategoryMatch.raw_product_id == raw_product_id).one()
            self.assertEqual("9", saved_match.category_id)


if __name__ == "__main__":
    unittest.main()
