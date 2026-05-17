from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.image_grid import ImageGridResponse, SplitImageGridResponse
from app.services.image_grid_service import ImageGridService

router = APIRouter(tags=["image-grid"])
service = ImageGridService()


@router.post(
    "/api/listings/{listing_id}/image-grid",
    response_model=ImageGridResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_image_grid(listing_id: int, db: Session = Depends(get_db)) -> ImageGridResponse:
    try:
        return service.create_grid(db, listing_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/api/image-grids/{grid_id}/split",
    response_model=SplitImageGridResponse,
)
def split_image_grid(grid_id: int, db: Session = Depends(get_db)) -> SplitImageGridResponse:
    try:
        return service.split_grid(db, grid_id)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if "not found" in detail else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc
