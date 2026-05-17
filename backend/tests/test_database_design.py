import unittest

from sqlalchemy import inspect

from app.db import Base, create_sqlite_engine
from app.models import database  # noqa: F401


class DatabaseDesignTests(unittest.TestCase):
    def test_all_tables_can_be_created(self) -> None:
        engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)

        table_names = set(inspect(engine).get_table_names())
        expected = {
            "cache_entries",
            "categories",
            "raw_products",
            "product_analysis",
            "category_matches",
            "listing_products",
            "skus",
            "product_images",
            "image_grids",
            "image_grid_items",
            "mutation_candidates",
            "prompt_templates",
            "model_providers",
            "ai_generation_logs",
            "membership_plans",
            "users",
            "usage_records",
            "export_jobs",
            "tasks",
        }
        self.assertEqual(expected, table_names)

    def test_all_tables_include_timestamps(self) -> None:
        engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        inspector = inspect(engine)

        for table_name in inspector.get_table_names():
            with self.subTest(table=table_name):
                columns = {column["name"] for column in inspector.get_columns(table_name)}
                self.assertIn("created_at", columns)
                self.assertIn("updated_at", columns)

    def test_model_providers_include_cost_strategy_fields(self) -> None:
        engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        inspector = inspect(engine)
        columns = {column["name"] for column in inspector.get_columns("model_providers")}
        for name in [
            "is_free",
            "is_local",
            "supports_vision",
            "supports_image",
            "supports_embedding",
        ]:
            with self.subTest(column=name):
                self.assertIn(name, columns)


if __name__ == "__main__":
    unittest.main()
