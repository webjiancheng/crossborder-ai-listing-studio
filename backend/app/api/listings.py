from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.database import ListingProduct, ProductImage, Sku
from app.schemas.api_design import ProductImageResponse
from app.services.listing_image_service import ListingImageService

router = APIRouter(prefix="/api/listings", tags=["listings"])
service = ListingImageService()


@router.get("/{listing_id}/skus")
def list_listing_skus(listing_id: int, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    listing = db.get(ListingProduct, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="listing not found")

    rows = db.query(Sku).filter(Sku.listing_product_id == listing_id).order_by(Sku.id.asc()).all()
    return [
        {
            "id": row.id,
            "sku_code": row.sku_code,
            "spec_name_1": row.spec_name_1,
            "spec_value_1": row.spec_value_1,
            "spec_name_2": row.spec_name_2,
            "spec_value_2": row.spec_value_2,
            "preview_image_id": row.preview_image_id,
            "preview_image_prompt": row.preview_image_prompt,
        }
        for row in rows
    ]


@router.post("/{listing_id}/images/generate", response_model=list[ProductImageResponse], status_code=status.HTTP_201_CREATED)
def generate_listing_images(listing_id: int, payload: dict[str, Any], db: Session = Depends(get_db)) -> list[ProductImageResponse]:
    listing = db.get(ListingProduct, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="listing not found")

    types = payload.get("types") or []
    if not isinstance(types, list) or not all(isinstance(item, str) for item in types):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid types")

    sku_ids = payload.get("sku_ids")
    if sku_ids is not None:
        if not isinstance(sku_ids, list) or not all(isinstance(item, int) for item in sku_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid sku_ids")

    created = service.generate_images(
        db,
        listing_id=listing_id,
        image_types=[str(item) for item in types],
        sku_ids=sku_ids,
    )
    db.commit()
    return [
        ProductImageResponse(
            id=item.id,
            listing_product_id=item.listing_product_id,
            image_type=item.image_type,
            image_path=item.image_path,
            source_type=item.source_type,
            prompt=item.prompt,
            model_provider=item.model_provider,
            grid_id=item.grid_id,
            grid_position=item.grid_position,
            sort_order=item.sort_order,
            selected=bool(item.selected),
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        for item in created
    ]

