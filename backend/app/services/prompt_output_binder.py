from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import ImageGrid, ImageGridItem, ListingProduct, ProductImage, Sku
from app.schemas.prompt_output import (
    DescriptionPromptOutput,
    ImagePromptOutput,
    SkuPromptOutput,
    TitlePromptOutput,
)


class PromptOutputBinder:
    def bind_title_output(self, db: Session, listing_id: int, output: TitlePromptOutput) -> ListingProduct:
        listing = self._get_listing(db, listing_id)
        listing.title_cn = output.recommended_title_cn
        listing.title_en = output.recommended_title_en
        listing.main_keyword = output.main_keyword
        listing.seo_keywords_json = json.dumps(output.seo_keywords, ensure_ascii=False)
        listing.risk_notes_json = json.dumps(output.risk_notes, ensure_ascii=False)
        db.flush()
        return listing

    def bind_image_output(self, db: Session, listing_id: int, output: ImagePromptOutput) -> None:
        self._get_listing(db, listing_id)

        if output.main_image_prompt:
            db.add(
                ProductImage(
                    listing_product_id=listing_id,
                    image_type="main",
                    image_path=None,
                    source_type="prompt_output",
                    prompt=output.main_image_prompt,
                    negative_prompt=output.negative_prompt,
                    model_provider="mock",
                    sort_order=1,
                    selected=True,
                )
            )

        if output.four_grid_prompt:
            grid = ImageGrid(
                listing_product_id=listing_id,
                image_path=None,
                source_type="prompt_output",
                prompt=output.four_grid_prompt,
                negative_prompt=output.negative_prompt,
                model_provider="mock",
                status="planned",
            )
            db.add(grid)
            db.flush()
            for item in output.grid_items:
                db.add(
                    ImageGridItem(
                        grid_id=grid.id,
                        image_path=None,
                        grid_position=item.position,
                        usage=item.usage,
                        selected=item.position == 1,
                    )
                )

        for index, prompt in enumerate(output.carousel_prompts, start=1):
            db.add(
                ProductImage(
                    listing_product_id=listing_id,
                    image_type="carousel",
                    image_path=None,
                    source_type="prompt_output",
                    prompt=prompt,
                    negative_prompt=output.negative_prompt,
                    model_provider="mock",
                    sort_order=index,
                    selected=index == 1,
                )
            )

        if output.size_image_prompt:
            db.add(
                ProductImage(
                    listing_product_id=listing_id,
                    image_type="size",
                    image_path=None,
                    source_type="prompt_output",
                    prompt=output.size_image_prompt,
                    negative_prompt=output.negative_prompt,
                    model_provider="mock",
                    sort_order=50,
                    selected=False,
                )
            )

        if output.package_image_prompt:
            db.add(
                ProductImage(
                    listing_product_id=listing_id,
                    image_type="package",
                    image_path=None,
                    source_type="prompt_output",
                    prompt=output.package_image_prompt,
                    negative_prompt=output.negative_prompt,
                    model_provider="mock",
                    sort_order=60,
                    selected=False,
                )
            )
        db.flush()

    def bind_sku_output(self, db: Session, listing_id: int, output: SkuPromptOutput) -> list[Sku]:
        self._get_listing(db, listing_id)
        existing = (
            db.query(Sku)
            .filter(Sku.listing_product_id == listing_id)
            .order_by(Sku.id.asc())
            .all()
        )

        bound_skus: list[Sku] = []
        for index, item in enumerate(output.sku_items):
            sku = existing[index] if index < len(existing) else Sku(listing_product_id=listing_id)
            if index >= len(existing):
                db.add(sku)
            sku.sku_code = item.sku_code
            sku.platform_sku = item.sku_code
            sku.spec_name_1 = output.spec_name_1 or sku.spec_name_1
            sku.spec_name_2 = output.spec_name_2 or sku.spec_name_2
            sku.spec_value_1 = item.spec_value_1
            sku.spec_value_2 = item.spec_value_2
            sku.preview_image_prompt = item.preview_image_prompt
            bound_skus.append(sku)
        db.flush()
        return bound_skus

    def bind_description_output(self, db: Session, listing_id: int, output: DescriptionPromptOutput) -> ListingProduct:
        listing = self._get_listing(db, listing_id)
        listing.description = output.description
        listing.selling_points_json = json.dumps(output.selling_points, ensure_ascii=False)
        listing.package_list_json = json.dumps(output.package_list, ensure_ascii=False)
        listing.notes_json = json.dumps(output.notes, ensure_ascii=False)
        db.flush()
        return listing

    def _get_listing(self, db: Session, listing_id: int) -> ListingProduct:
        listing = db.get(ListingProduct, listing_id)
        if listing is None:
            raise AppError(
                code="listing_not_found",
                message=f"listing_product {listing_id} not found",
                status_code=404,
                details={"listing_id": listing_id},
            )
        return listing
