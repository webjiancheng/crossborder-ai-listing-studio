import os
import tempfile
import unittest

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.core.errors import AppError
from app.models.database import CategoryMatch, ListingProduct, ProductAnalysis, ProductImage, RawProduct, Sku
from app.services import ExportFieldService, ExportService
from app.services.export_service import (
    RequiredFieldMissingError,
    apply_transform_rules,
    resolve_source_path,
    validate_field_rules,
)


class ExportFieldSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.field_service = ExportFieldService()
        self.export_service = ExportService(export_dir=os.path.join(self.temp_dir.name, "exports"))

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_can_read_builtin_export_field_configs_sorted(self) -> None:
        with Session(self.engine) as session:
            configs = self.field_service.list_configs(session, platform="temu", template_code="non_apparel")
            self.assertGreaterEqual(len(configs), 4)
            self.assertEqual("Category ID", configs[0].field_label)
            self.assertEqual(sorted(item.display_order for item in configs), [item.display_order for item in configs])

    def test_can_resolve_source_path_for_category_match(self) -> None:
        value = resolve_source_path(
            listing=None,
            raw_product=None,
            analysis=None,
            category_match=CategoryMatch(category_id="CAT-9"),
            skus=[],
            images=[],
            settings=None,
            custom=None,
            source_path="category_match.category_id",
        )
        self.assertEqual("CAT-9", value)

    def test_can_resolve_analysis_images_settings_and_custom_paths(self) -> None:
        analysis = ProductAnalysis(
            raw_product_id=1,
            product_dna_json='{"product_identity":{"product_name":"Bottle"},"material":"plastic"}',
            visual_attributes_json='{"colors":["blue"]}',
            text_attributes_json="{}",
            sku_attributes_json="{}",
            confidence_scores_json="{}",
            evidence_sources_json="{}",
            risk_flags_json="[]",
        )
        images = [
            ProductImage(listing_product_id=1, image_type="carousel", image_path="a.png"),
            ProductImage(listing_product_id=1, image_type="carousel", image_path="b.png"),
            ProductImage(listing_product_id=1, image_type="material", image_path="material.png"),
        ]
        self.assertEqual(
            "Bottle",
            resolve_source_path(
                listing=None,
                raw_product=None,
                analysis=analysis,
                category_match=None,
                skus=[],
                images=images,
                settings={"origin_place": "CN"},
                custom={"brand": "Demo"},
                source_path="analysis.product_identity.product_name",
            ),
        )
        self.assertEqual(
            ["a.png", "b.png"],
            resolve_source_path(
                listing=None,
                raw_product=None,
                analysis=analysis,
                category_match=None,
                skus=[],
                images=images,
                settings={"origin_place": "CN"},
                custom={"brand": "Demo"},
                source_path="images.carousel_urls",
            ),
        )
        self.assertEqual(
            "CN",
            resolve_source_path(
                listing=None,
                raw_product=None,
                analysis=analysis,
                category_match=None,
                skus=[],
                images=images,
                settings={"origin_place": "CN"},
                custom={"brand": "Demo"},
                source_path="settings.origin_place",
            ),
        )
        self.assertEqual(
            "Demo",
            resolve_source_path(
                listing=None,
                raw_product=None,
                analysis=analysis,
                category_match=None,
                skus=[],
                images=images,
                settings={"origin_place": "CN"},
                custom={"brand": "Demo"},
                source_path="custom.brand",
            ),
        )

    def test_transform_rules_apply_expected_output(self) -> None:
        self.assertEqual("hello", apply_transform_rules("  hello  ", "trim"))
        self.assertEqual("a\nb", apply_transform_rules(["a", "b"], "join_lines"))
        self.assertEqual("a, b", apply_transform_rules(["a", "b"], "join_comma"))
        self.assertEqual(12.35, apply_transform_rules(12.345, "round_2"))
        self.assertEqual("fallback", apply_transform_rules("", "default_if_empty:fallback"))
        self.assertEqual("one\ntwo", apply_transform_rules(["one", "two", "three"], "url_lines_max_10|max_length:7"))

    def test_validator_rules_apply_expected_checks(self) -> None:
        validate_field_rules(
            field_label="Price",
            field_key="price",
            value=1.5,
            validator_rule="number_min:0",
            resolved_values={},
        )
        validate_field_rules(
            field_label="Count",
            field_key="count",
            value=2,
            validator_rule="integer_min:1",
            resolved_values={},
        )
        validate_field_rules(
            field_label="Images",
            field_key="images",
            value=["a.png", "b.png"],
            validator_rule="max_images:3",
            resolved_values={},
        )
        validate_field_rules(
            field_label="Dependent",
            field_key="dependent",
            value="ok",
            validator_rule="required_if:sensitive_flag=Yes",
            resolved_values={"sensitive_flag": "No"},
        )

        with self.assertRaises(RequiredFieldMissingError):
            validate_field_rules(
                field_label="Dependent",
                field_key="dependent",
                value="",
                validator_rule="required_if:sensitive_flag=Yes",
                resolved_values={"sensitive_flag": "Yes"},
            )

    def test_required_field_missing_raises_error(self) -> None:
        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/1", raw_title="Raw")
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
            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id=None,
                    category_name="Unknown",
                    category_path="Unknown",
                    confidence=10,
                    reason="missing",
                    need_manual_review=True,
                )
            )
            session.commit()

            with self.assertRaises(AppError) as ctx:
                self.export_service.export_listing_to_xlsx(
                    session,
                    listing_product_id=listing.id,
                    platform="temu",
                    template_key="non_apparel",
                )
            self.assertEqual("export_validation_failed", ctx.exception.code)

    def test_export_uses_builtin_field_config_values(self) -> None:
        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/2", raw_title="Raw")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(
                raw_product_id=raw.id,
                platform="temu",
                category_id="LISTING-CAT",
                title_cn="Bottle CN",
                title_en="Bottle EN",
                description="Description",
                package_list_json='["bottle","lid"]',
                status="ready",
            )
            session.add(listing)
            session.commit()
            session.refresh(listing)

            session.add(
                CategoryMatch(
                    raw_product_id=raw.id,
                    platform="temu",
                    category_id="MATCH-CAT",
                    category_name="Water Bottles",
                    category_path="Home > Bottle",
                    confidence=95,
                    reason="matched",
                    need_manual_review=False,
                )
            )
            session.add(Sku(listing_product_id=listing.id, sku_code="SKU-9", suggested_price=18.8, stock=12))
            session.commit()

            job = self.export_service.export_listing_to_xlsx(
                session,
                listing_product_id=listing.id,
                platform="temu",
                template_key="non_apparel",
            )

            workbook = load_workbook(job.export_path)
            sheet = workbook.active
            headers = [cell.value for cell in sheet[1]]
            values = [cell.value for cell in sheet[2]]
            self.assertEqual("Category ID", headers[0])
            self.assertEqual("MATCH-CAT", values[0])
            self.assertEqual("Bottle CN", values[1])

    def test_export_supports_transform_and_custom_context(self) -> None:
        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/3", raw_title="Raw")
            session.add(raw)
            session.commit()
            session.refresh(raw)

            listing = ListingProduct(raw_product_id=raw.id, platform="temu", title_cn="  Bottle CN  ", status="ready")
            session.add(listing)
            session.add(CategoryMatch(raw_product_id=raw.id, platform="temu", category_id="CAT-8", category_name="Bottle", category_path="Home > Bottle", confidence=90, reason="fixture", need_manual_review=False))
            session.commit()
            session.refresh(listing)

            field_mappings = [
                {
                    "field_key": "custom_brand",
                    "field_label": "Custom Brand",
                    "source_path": "custom.brand",
                    "required": True,
                    "default_value": "",
                    "transform_rule": "trim|max_length:4",
                    "validator_rule": "not_empty",
                    "display_order": 1,
                },
                {
                    "field_key": "title",
                    "field_label": "Title",
                    "source_path": "listing.title_cn",
                    "required": True,
                    "default_value": "",
                    "transform_rule": "trim",
                    "validator_rule": "not_empty",
                    "display_order": 2,
                },
            ]

            job = self.export_service.export_listing_to_xlsx(
                session,
                listing_product_id=listing.id,
                platform="temu",
                template_key="non_apparel",
                field_mappings=field_mappings,
                custom={"brand": " DemoBrand "},
            )

            workbook = load_workbook(job.export_path)
            sheet = workbook.active
            values = [cell.value for cell in sheet[2]]
            self.assertEqual("Demo", values[0])
            self.assertEqual("Bottle CN", values[1])


if __name__ == "__main__":
    unittest.main()
