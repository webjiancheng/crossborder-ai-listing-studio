from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.product_intelligence_service import ProductIntelligenceService
from app.schemas.product_intelligence import ProductAnalysisResponse

router = APIRouter(prefix="/api/products", tags=["products"])
service = ProductIntelligenceService()


@router.post("/{raw_product_id}/analyze", response_model=ProductAnalysisResponse, status_code=status.HTTP_201_CREATED)
def analyze_product(raw_product_id: int, db: Session = Depends(get_db)) -> ProductAnalysisResponse:
    try:
        return service.analyze_product(db, raw_product_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{raw_product_id}/analysis", response_model=ProductAnalysisResponse)
def get_product_analysis(raw_product_id: int, db: Session = Depends(get_db)) -> ProductAnalysisResponse:
    analysis = service.get_latest_analysis(db, raw_product_id)
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="analysis not found")
    return analysis
