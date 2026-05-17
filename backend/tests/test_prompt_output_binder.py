import os
import tempfile
import unittest

from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import ImageGrid, ImageGridItem, ListingProduct, ProductImage, RawProduct, Sku
from app.schemas.prompt_output import (
    DescriptionPromptOutput,
    ImageGridItemOutput,
    ImagePromptOutput,
    SkuItemOutput,
    SkuPromptOutput,
    TitlePromptOutput,
)
from app.services import PromptOutputBinder


class PromptOutputBinderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.binder = PromptOutputBinder()

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def _seed_listing(self) -> int:
        with Session(self.engine) as session:
            raw = RawProduct(source_platform="mock", source_url="https://example.com/p/1", raw_title="Bottle")
            session.add(raw)
            session.flush()
            listing = ListingProduct(raw_product_id=raw.id, platform="temu", category_id="1001", status="draft")
            session.add(listing)
            session.commit()
            return listing.id

    def test_binder_writes_structured_outputs_into_models(self) -> None:
        listing_id = self._seed_listing()

        with Session(self.engine) as session:
            self.binder.bind_title_output(
                session,
                listing_id,
                TitlePromptOutput(
                    recommended_title_cn="Bottle CN",
                    recommended_title_en="Bottle EN",
                    title_candidates=["Bottle CN", "Bottle EN"],
                    main_keyword="bottle",
                    seo_keywords=["bottle", "travel"],
                    risk_notes=["review quantity wording"],
                ),
            )
            self.binder.bind_sku_output(
                session,
                listing_id,
                SkuPromptOutput(
                    spec_name_1="Quantity",
                    spec_name_2="Color",
                    sku_items=[
                        SkuItemOutput(sku_code="SKU-1", spec_value_1="1 pc", spec_value_2="blue", preview_image_prompt="sku prompt"),
                        SkuItemOutput(sku_code="SKU-2", spec_value_1="2 pcs", spec_value_2="blue", preview_image_prompt="sku prompt 2"),
                    ],
                ),
            )
            self.binder.bind_description_output(
                session,
                listing_id,
                DescriptionPromptOutput(
                    description="Listing description",
                    selling_points=["point 1", "point 2"],
                    package_list=["bottle", "lid"],
                    notes=["note 1"],
                ),
            )
            self.binder.bind_image_output(
                session,
                listing_id,
                ImagePromptOutput(
                    image_strategy="clean hero",
                    main_image_prompt="main prompt",
                    four_grid_prompt="four-grid prompt",
                    negative_prompt="no logo",
                    grid_items=[
                        ImageGridItemOutput(position=1, usage="main_image"),
                        ImageGridItemOutput(position=2, usage="feature"),
                    ],
                    carousel_prompts=["carousel 1", "carousel 2"],
                    size_image_prompt="size prompt",
                    package_image_prompt="package prompt",
                ),
            )
            session.commit()

            listing = session.get(ListingProduct, listing_id)
            self.assertEqual("Bottle CN", listing.title_cn)
            self.assertEqual("Bottle EN", listing.title_en)
            self.assertEqual("bottle", listing.main_keyword)
            self.assertIn("travel", listing.seo_keywords_json or "")
            self.assertIn("point 1", listing.selling_points_json or "")
            self.assertIn("note 1", listing.notes_json or "")

            skus = session.query(Sku).filter(Sku.listing_product_id == listing_id).order_by(Sku.id.asc()).all()
            self.assertEqual(2, len(skus))
            self.assertEqual("SKU-1", skus[0].platform_sku)
            self.assertEqual("sku prompt", skus[0].preview_image_prompt)

            images = session.query(ProductImage).filter(ProductImage.listing_product_id == listing_id).all()
            self.assertGreaterEqual(len(images), 4)
            self.assertTrue(any(item.image_type == "main" for item in images))
            self.assertTrue(any(item.image_type == "carousel" for item in images))

            grid = session.query(ImageGrid).filter(ImageGrid.listing_product_id == listing_id).one()
            self.assertEqual("no logo", grid.negative_prompt)
            grid_items = session.query(ImageGridItem).filter(ImageGridItem.grid_id == grid.id).order_by(ImageGridItem.id.asc()).all()
            self.assertEqual("main_image", grid_items[0].usage)


if __name__ == "__main__":
    unittest.main()
