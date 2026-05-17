from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.category_matching import CategoryMatchResponse
from app.services.category_matching_service import CategoryMatchingService

router = APIRouter(prefix="/api/products", tags=["category-matching"])
service = CategoryMatchingService()


@router.post(
    "/{raw_product_id}/match-category",
    response_model=CategoryMatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def match_category(raw_product_id: int, db: Session = Depends(get_db)) -> CategoryMatchResponse:
    try:
        return service.match_category(db, raw_product_id)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if "not found" in detail else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc
