from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.category_matching import CategoryMatchResponse, CategoryCandidate, CategorySearchResponse, ConfirmCategoryRequest
from app.services.category_matching_service import CategoryMatchingService

router = APIRouter(prefix="/api", tags=["category-matching"])
service = CategoryMatchingService()


@router.post(
    "/products/{raw_product_id}/match-category",
    response_model=CategoryMatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def match_category(raw_product_id: int, db: Session = Depends(get_db)) -> CategoryMatchResponse:
    return service.match_category(db, raw_product_id)


@router.get("/products/{raw_product_id}/category-candidates", response_model=list[CategoryCandidate])
def get_category_candidates(raw_product_id: int, db: Session = Depends(get_db)) -> list[CategoryCandidate]:
    return service.get_category_candidates(db, raw_product_id)


@router.post("/products/{raw_product_id}/confirm-category", response_model=CategoryMatchResponse)
def confirm_category(
    raw_product_id: int,
    payload: ConfirmCategoryRequest,
    db: Session = Depends(get_db),
) -> CategoryMatchResponse:
    return service.confirm_category(db, raw_product_id, payload.category_id)


@router.get("/categories/search", response_model=CategorySearchResponse)
def search_categories(q: str, db: Session = Depends(get_db)) -> CategorySearchResponse:
    return service.search_categories(db, q)
