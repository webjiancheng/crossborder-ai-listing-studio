from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db import get_db
from app.models.database import RawProduct
from app.schemas.api_design import RawProductCreateRequest, RawProductResponse
from app.schemas.product_intelligence import ConfirmAnalysisFieldRequest
from app.services.product_intelligence_service import ProductIntelligenceService
from app.schemas.product_intelligence import ProductAnalysisResponse

router = APIRouter(prefix="/api/products", tags=["products"])
service = ProductIntelligenceService()


@router.get("", response_model=list[RawProductResponse])
def list_products(db: Session = Depends(get_db)) -> list[RawProductResponse]:
    products = db.query(RawProduct).order_by(RawProduct.id.asc()).all()
    return [_to_product_response(item) for item in products]


@router.post("", response_model=RawProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: RawProductCreateRequest, db: Session = Depends(get_db)) -> RawProductResponse:
    product = RawProduct(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return _to_product_response(product)


@router.get("/{raw_product_id}", response_model=RawProductResponse)
def get_product(raw_product_id: int, db: Session = Depends(get_db)) -> RawProductResponse:
    product = db.get(RawProduct, raw_product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")
    return _to_product_response(product)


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
        raise AppError(
            code="analysis_not_found",
            message="analysis not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"raw_product_id": raw_product_id},
        )
    return analysis


@router.post("/{raw_product_id}/analysis/recheck", response_model=ProductAnalysisResponse, status_code=status.HTTP_201_CREATED)
def recheck_product_analysis(raw_product_id: int, db: Session = Depends(get_db)) -> ProductAnalysisResponse:
    return service.recheck_analysis(db, raw_product_id)


@router.post("/{raw_product_id}/analysis/confirm-field", response_model=ProductAnalysisResponse)
def confirm_product_analysis_field(
    raw_product_id: int,
    payload: ConfirmAnalysisFieldRequest,
    db: Session = Depends(get_db),
) -> ProductAnalysisResponse:
    return service.confirm_analysis_field(
        db,
        raw_product_id,
        field_name=payload.field_name,
        value=payload.value,
        confidence=payload.confidence,
        sources=payload.sources,
    )


def _to_product_response(product: RawProduct) -> RawProductResponse:
    return RawProductResponse(
        id=product.id,
        source_platform=product.source_platform,
        source_url=product.source_url,
        raw_title=product.raw_title,
        raw_price=product.raw_price,
        raw_images_json=product.raw_images_json,
        raw_skus_json=product.raw_skus_json,
        raw_description=product.raw_description,
        raw_attributes_json=product.raw_attributes_json,
        page_screenshot_path=product.page_screenshot_path,
        status=product.status,
        created_at=product.created_at,
        updated_at=product.updated_at,
    )
