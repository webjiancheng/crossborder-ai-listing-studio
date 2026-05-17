from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.fine_operation import FineOperationResponse
from app.services.fine_operation_service import FineOperationService

router = APIRouter(prefix="/api/products", tags=["fine-operation"])
service = FineOperationService()


@router.post(
    "/{raw_product_id}/fine-operation",
    response_model=FineOperationResponse,
    status_code=status.HTTP_201_CREATED,
)
def fine_operation(raw_product_id: int, db: Session = Depends(get_db)) -> FineOperationResponse:
    try:
        return service.run(db, raw_product_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
