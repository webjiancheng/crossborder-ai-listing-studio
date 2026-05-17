from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.database import ProductImage
from app.schemas.api_design import ProductImageResponse
from app.schemas.image_grid import (
    AssignImageGridItemRequest,
    CreateImageGridRequest,
    ImageGridItemResponse,
    ImageGridResponse,
    SplitImageGridResponse,
)
from app.services.image_grid_service import ImageGridService

router = APIRouter(tags=["image-grid"])
service = ImageGridService()


@router.post(
    "/api/listings/{listing_id}/image-grid",
    response_model=ImageGridResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_image_grid(
    listing_id: int,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ImageGridResponse:
    return service.create_grid(db, listing_id, user_id=user_id, use_own_api_key=use_own_api_key)


@router.post(
    "/api/listings/{listing_id}/image-grid/plan",
    response_model=ImageGridResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_image_grid_with_mode(
    listing_id: int,
    payload: CreateImageGridRequest,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ImageGridResponse:
    return service.create_grid(
        db,
        listing_id,
        mode=payload.mode,
        user_id=user_id,
        use_own_api_key=use_own_api_key,
    )


@router.post(
    "/api/image-grids/{grid_id}/split",
    response_model=SplitImageGridResponse,
)
def split_image_grid(grid_id: int, db: Session = Depends(get_db)) -> SplitImageGridResponse:
    return service.split_grid(db, grid_id)


@router.post(
    "/api/image-grid-items/{item_id}/assign",
    response_model=ImageGridItemResponse,
)
def assign_image_grid_item(
    item_id: int,
    payload: AssignImageGridItemRequest,
    db: Session = Depends(get_db),
) -> ImageGridItemResponse:
    return service.assign_grid_item(
        db,
        item_id,
        usage=payload.usage,
        assigned_listing_product_id=payload.assigned_listing_product_id,
    )


@router.get(
    "/api/listings/{listing_id}/images",
    response_model=list[ProductImageResponse],
)
def list_listing_images(listing_id: int, db: Session = Depends(get_db)) -> list[ProductImageResponse]:
    images = (
        db.query(ProductImage)
        .filter(ProductImage.listing_product_id == listing_id)
        .order_by(ProductImage.id.asc())
        .all()
    )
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
            selected=item.selected,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        for item in images
    ]
