from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.fine_operation import FineOperationPreviewResponse, FineOperationResponse
from app.services.fine_operation_service import FineOperationService

router = APIRouter(prefix="/api/products", tags=["fine-operation"])
service = FineOperationService()


@router.get(
    "/{raw_product_id}/fine-operation/preview",
    response_model=FineOperationPreviewResponse,
)
def fine_operation_preview(
    raw_product_id: int,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> FineOperationPreviewResponse:
    return service.preview(db, raw_product_id, user_id=user_id, use_own_api_key=use_own_api_key)


@router.post(
    "/{raw_product_id}/fine-operation",
    response_model=FineOperationResponse,
    status_code=status.HTTP_201_CREATED,
)
def fine_operation(
    raw_product_id: int,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> FineOperationResponse:
    return service.run(db, raw_product_id, user_id=user_id, use_own_api_key=use_own_api_key)
