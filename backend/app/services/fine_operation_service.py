from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.database import CategoryMatch, ListingProduct, ProductAnalysis, ProductImage, RawProduct, Sku
from app.schemas.fine_operation import FineOperationResponse, FineOperationResult
from app.schemas.product_intelligence import ProductDNA


class FineOperationService:
    def run(self, db: Session, raw_product_id: int) -> FineOperationResponse:
        raw_product = db.get(RawProduct, raw_product_id)
        if raw_product is None:
            raise ValueError(f"raw_product {raw_product_id} not found")

        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        if analysis is None:
            raise ValueError(f"product_analysis for raw_product {raw_product_id} not found")

        category_match = (
            db.query(CategoryMatch)
            .filter(CategoryMatch.raw_product_id == raw_product_id)
            .order_by(CategoryMatch.id.desc())
            .first()
        )
        if category_match is None:
            raise ValueError(f"category_match for raw_product {raw_product_id} not found")

        product_dna = ProductDNA.model_validate_json(analysis.product_dna_json or "{}")
        result = self._build_result(raw_product, product_dna, category_match)

        listing = ListingProduct(
            raw_product_id=raw_product_id,
            mode=result.mode,
            mutation_type="none",
            platform=category_match.platform,
            category_id=result.category_id,
            title_cn=result.title_cn,
            title_en=result.title_en,
            description=result.description,
            selling_points_json=json.dumps(result.selling_points),
            package_list_json=json.dumps(result.package_list),
            status="draft",
        )
        db.add(listing)
        db.flush()

        for sku_item in result.sku_plan.get("items", []):
            db.add(
                Sku(
                    listing_product_id=listing.id,
                    sku_code=sku_item.get("sku_code"),
                    spec_name_1=sku_item.get("spec_name_1"),
                    spec_value_1=sku_item.get("spec_value_1"),
                    spec_name_2=sku_item.get("spec_name_2"),
                    spec_value_2=sku_item.get("spec_value_2"),
                    purchase_price=sku_item.get("purchase_price"),
                    suggested_price=sku_item.get("suggested_price"),
                    stock=sku_item.get("stock"),
                    package_list_json=json.dumps(result.package_list),
                )
            )

        image_plan = result.image_plan
        db.add(
            ProductImage(
                listing_product_id=listing.id,
                image_type="four_grid_prompt",
                image_path=None,
                source_type="mock_plan",
                prompt=str(image_plan.get("four_grid_prompt", "")),
                model_provider="mock",
                grid_position=None,
                sort_order=1,
                selected=True,
            )
        )

        db.commit()
        db.refresh(listing)
        return self._to_response(listing)

    def _build_result(self, raw_product: RawProduct, product_dna: ProductDNA, category_match: CategoryMatch) -> FineOperationResult:
        main_keyword = product_dna.product_identity.product_type or (product_dna.category_keywords[0] if product_dna.category_keywords else "product")
        colors = product_dna.sku_attributes.colors or product_dna.visual_attributes.colors
        quantity_options = product_dna.sku_attributes.quantity_options or ["1 pc"]
        seo_keywords = list(dict.fromkeys((product_dna.category_keywords + product_dna.text_attributes.raw_keywords)[:6]))

        selling_points = [
            f"Based on original product evidence for {product_dna.product_identity.product_name or raw_product.raw_title or 'product'}",
            f"Mapped to category {category_match.category_name or category_match.category_id}",
            "Uses only observed SKU and title facts without inventing new functions",
        ]
        description = (
            f"{product_dna.product_identity.product_name or raw_product.raw_title or 'Product'} "
            f"is prepared for listing under {category_match.category_name or 'selected category'}. "
            f"Keywords: {', '.join(seo_keywords[:4])}."
        )
        package_list = [quantity_options[0]]
        if colors:
            package_list.append(f"Color option: {colors[0]}")

        sku_items = []
        for index, quantity in enumerate(quantity_options, start=1):
            sku_items.append(
                {
                    "sku_code": f"SKU-{raw_product.id}-{index}",
                    "spec_name_1": "Quantity",
                    "spec_value_1": quantity,
                    "spec_name_2": "Color" if colors else None,
                    "spec_value_2": colors[min(index - 1, len(colors) - 1)] if colors else None,
                    "purchase_price": raw_product.raw_price,
                    "suggested_price": round((raw_product.raw_price or 0) * 2.2, 2) if raw_product.raw_price else None,
                    "stock": 100,
                }
            )

        image_plan = {
            "cover_strategy": f"Focus on {main_keyword} with clean product presentation",
            "detail_strategy": "Use ProductDNA evidence for detail and usage frames",
            "four_grid_prompt": (
                f"Create a four-grid product showcase for {product_dna.product_identity.product_name or raw_product.raw_title or 'product'}, "
                f"category {category_match.category_name or category_match.category_id}, "
                f"highlight keywords: {', '.join(seo_keywords[:4])}"
            ),
        }
        price_plan = {
            "purchase_price": raw_product.raw_price,
            "suggested_price": round((raw_product.raw_price or 0) * 2.2, 2) if raw_product.raw_price else None,
            "pricing_note": "Mock profit suggestion based on source price only",
        }

        return FineOperationResult(
            category_id=category_match.category_id or "",
            title_cn=f"{product_dna.product_identity.product_name or raw_product.raw_title or '商品'} 优化上架款",
            title_en=f"{product_dna.product_identity.product_name or raw_product.raw_title or 'Product'} Listing",
            main_keyword=main_keyword,
            seo_keywords=seo_keywords,
            selling_points=selling_points,
            description=description,
            sku_plan={"items": sku_items},
            image_plan=image_plan,
            package_list=package_list,
            price_plan=price_plan,
            risk_notes=["manual category review required"] if category_match.need_manual_review else [],
        )

    def _to_response(self, listing: ListingProduct) -> FineOperationResponse:
        return FineOperationResponse(
            listing_product_id=listing.id,
            raw_product_id=listing.raw_product_id,
            mode=listing.mode or "",
            category_id=listing.category_id,
            title_cn=listing.title_cn,
            title_en=listing.title_en,
            description=listing.description,
            selling_points_json=listing.selling_points_json,
            package_list_json=listing.package_list_json,
            status=listing.status,
            created_at=listing.created_at,
            updated_at=listing.updated_at,
        )
