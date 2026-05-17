import json
import os
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import PromptTemplate
from app.prompts import PromptRenderer


class PromptSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.prompts_root = Path.cwd() / "prompts"
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.renderer = PromptRenderer(self.prompts_root)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_render_replaces_variables_for_task_type(self) -> None:
        rendered = self.renderer.render(
            "fine_operation",
            {
                "raw_product": {"title": "Bottle"},
                "product_dna": {"product_type": "bottle"},
                "category_match": {"category_name": "Water Bottles"},
            },
        )
        self.assertIn("Bottle", rendered)
        self.assertIn("Water Bottles", rendered)
        self.assertNotIn("{raw_product}", rendered)

    def test_render_replaces_variables_for_title_prompt(self) -> None:
        rendered = self.renderer.render(
            "title_cn",
            {
                "raw_title": "Portable water bottle",
                "product_dna": {"product_type": "bottle", "colors": ["blue"]},
                "category_path": "Home > Drinkware > Water Bottles",
                "sku_info": [{"quantity": "2 pcs", "color": "blue"}],
                "platform": "Temu",
                "forbidden_words": ["best", "official"],
                "user_requirement": "focus on travel use",
            },
        )
        self.assertIn("Portable water bottle", rendered)
        self.assertIn("Home > Drinkware > Water Bottles", rendered)
        self.assertIn("focus on travel use", rendered)
        self.assertNotIn("{raw_title}", rendered)

    def test_render_replaces_variables_for_image_prompt(self) -> None:
        rendered = self.renderer.render(
            "image_main",
            {
                "platform": "Temu",
                "product_dna": {"product_type": "bottle", "colors": ["blue"]},
                "category_path": "Home > Drinkware > Water Bottles",
                "sku_info": [{"quantity": "2 pcs", "color": "blue"}],
                "package_list": ["bottle", "lid"],
                "user_requirement": "clean white background",
            },
        )
        self.assertIn("Temu", rendered)
        self.assertIn("clean white background", rendered)
        self.assertIn("Water Bottles", rendered)
        self.assertNotIn("{platform}", rendered)

    def test_sync_defaults_to_db_saves_prompt_templates(self) -> None:
        with Session(self.engine) as session:
            synced = self.renderer.sync_defaults_to_db(session)
            count = session.scalar(select(func.count()).select_from(PromptTemplate))
            self.assertEqual(22, len(synced))
            self.assertEqual(22, count)
            fine_operation = (
                session.query(PromptTemplate)
                .filter(PromptTemplate.template_key == "fine_operation")
                .order_by(PromptTemplate.id.desc())
                .first()
            )
            self.assertIsNotNone(fine_operation)
            variables = json.loads(fine_operation.variables_json or "[]")
            self.assertIn("raw_product", variables)
            self.assertIn("product_dna", variables)
            self.assertIn("category_match", variables)

            title_cn = (
                session.query(PromptTemplate)
                .filter(PromptTemplate.template_key == "title_cn")
                .order_by(PromptTemplate.id.desc())
                .first()
            )
            self.assertIsNotNone(title_cn)
            title_variables = json.loads(title_cn.variables_json or "[]")
            self.assertIn("raw_title", title_variables)
            self.assertIn("forbidden_words", title_variables)
            self.assertIn("user_requirement", title_variables)

            image_main = (
                session.query(PromptTemplate)
                .filter(PromptTemplate.template_key == "image_main")
                .order_by(PromptTemplate.id.desc())
                .first()
            )
            self.assertIsNotNone(image_main)
            image_variables = json.loads(image_main.variables_json or "[]")
            self.assertIn("product_dna", image_variables)
            self.assertIn("package_list", image_variables)
            self.assertIn("user_requirement", image_variables)

    def test_render_missing_variables_raises_error(self) -> None:
        with self.assertRaises(ValueError):
            self.renderer.render("category_match", {"platform": "temu"})


if __name__ == "__main__":
    unittest.main()
