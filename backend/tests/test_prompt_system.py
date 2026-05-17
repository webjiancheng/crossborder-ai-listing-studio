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

    def test_sync_defaults_to_db_saves_prompt_templates(self) -> None:
        with Session(self.engine) as session:
            synced = self.renderer.sync_defaults_to_db(session)
            count = session.scalar(select(func.count()).select_from(PromptTemplate))
            self.assertEqual(10, len(synced))
            self.assertEqual(10, count)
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

    def test_render_missing_variables_raises_error(self) -> None:
        with self.assertRaises(ValueError):
            self.renderer.render("category_match", {"platform": "temu"})


if __name__ == "__main__":
    unittest.main()
