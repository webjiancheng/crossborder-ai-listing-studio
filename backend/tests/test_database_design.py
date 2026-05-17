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
            "export_field_configs",
            "package_items",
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
            "base_url",
            "api_key",
            "model_name",
            "is_free",
            "is_local",
            "supports_text",
            "supports_vision",
            "supports_image",
            "supports_embedding",
        ]:
            with self.subTest(column=name):
                self.assertIn(name, columns)

    def test_category_and_package_item_tables_include_template_fields(self) -> None:
        engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        inspector = inspect(engine)

        category_columns = {column["name"] for column in inspector.get_columns("categories")}
        for name in ["template_code", "level_1", "level_2", "level_3", "level_4", "level_5", "enabled"]:
            with self.subTest(table="categories", column=name):
                self.assertIn(name, category_columns)

        package_columns = {column["name"] for column in inspector.get_columns("package_items")}
        for name in ["platform", "template_code", "vid", "unit", "name", "keywords_json", "enabled"]:
            with self.subTest(table="package_items", column=name):
                self.assertIn(name, package_columns)

    def test_prompt_output_binding_columns_exist(self) -> None:
        engine = create_sqlite_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        inspector = inspect(engine)

        listing_columns = {column["name"] for column in inspector.get_columns("listing_products")}
        for name in ["main_keyword", "seo_keywords_json", "notes_json", "risk_notes_json"]:
            with self.subTest(table="listing_products", column=name):
                self.assertIn(name, listing_columns)

        sku_columns = {column["name"] for column in inspector.get_columns("skus")}
        for name in ["platform_sku", "preview_image_prompt"]:
            with self.subTest(table="skus", column=name):
                self.assertIn(name, sku_columns)

        image_columns = {column["name"] for column in inspector.get_columns("product_images")}
        self.assertIn("negative_prompt", image_columns)

        grid_columns = {column["name"] for column in inspector.get_columns("image_grids")}
        self.assertIn("negative_prompt", grid_columns)
        self.assertIn("image_strategy_json", grid_columns)

        grid_item_columns = {column["name"] for column in inspector.get_columns("image_grid_items")}
        self.assertIn("usage", grid_item_columns)
        self.assertIn("assigned_listing_product_id", grid_item_columns)


if __name__ == "__main__":
    unittest.main()
