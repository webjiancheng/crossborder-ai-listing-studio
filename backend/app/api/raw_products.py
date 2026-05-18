from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.database import CategoryMatch, ImageGrid, ImageGridItem, ListingProduct, MutationCandidate, ProductAnalysis, ProductImage, RawProduct, Sku
from app.schemas.api_design import ExtensionRawProductCreateRequest, ExtensionRawProductSyncResponse, RawProductResponse

router = APIRouter(prefix="/api/raw-products", tags=["raw-products"])


@router.get("", response_model=list[RawProductResponse])
def list_raw_products(db: Session = Depends(get_db)) -> list[RawProductResponse]:
    products = db.query(RawProduct).order_by(RawProduct.id.desc()).all()
    return [_to_product_response(item) for item in products]


@router.post("", response_model=ExtensionRawProductSyncResponse, status_code=status.HTTP_201_CREATED)
def create_raw_product(payload: ExtensionRawProductCreateRequest, db: Session = Depends(get_db)) -> ExtensionRawProductSyncResponse:
    attributes = {
        "source_id": payload.sourceId,
        "platform_sku": payload.platformSku,
        "category_path": payload.categoryPath,
        "shop_name": payload.shopName,
        "attributes_text": payload.attributesText,
        "sku_text": payload.skuText,
        "stock": payload.stock,
        "main_image": payload.mainImage,
        "main_images": payload.mainImages,
        "carousel_images": payload.carouselImages,
        "sku_images": payload.skuImages,
        "detail_images": payload.detailImages,
        "size_chart_images": payload.sizeChartImages,
        "video_url": payload.videoUrl,
        "collector": payload.collector,
        "currency": payload.currency,
        "original_price": payload.originalPrice,
        "debug": payload.debug,
    }
    images = list(dict.fromkeys([*payload.mainImages, *payload.skuImages, *payload.detailImages, *payload.sizeChartImages]))
    product = _find_existing_raw_product(db, payload)
    if product is None:
        product = RawProduct(status="raw")
        db.add(product)

    product.source_platform = payload.platform
    product.source_url = payload.url
    product.raw_title = payload.title
    product.raw_price = _coerce_price(payload.price)
    product.raw_images_json = json.dumps(images, ensure_ascii=False)
    product.raw_skus_json = json.dumps(
        {
            "sku_images": payload.skuImages,
            "sku_text": payload.skuText,
        },
        ensure_ascii=False,
    )
    product.raw_description = payload.attributesText
    product.raw_attributes_json = json.dumps(attributes, ensure_ascii=False)
    product.page_screenshot_path = payload.screenshot
    product.status = product.status or "raw"
    db.commit()
    db.refresh(product)
    return ExtensionRawProductSyncResponse(id=product.id, raw_product_id=product.id, status=product.status or "raw")


@router.delete("/{raw_product_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_raw_product(raw_product_id: int, db: Session = Depends(get_db)) -> Response:
    product = db.get(RawProduct, raw_product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")

    listing_ids = [item[0] for item in db.query(ListingProduct.id).filter(ListingProduct.raw_product_id == raw_product_id).all()]
    if listing_ids:
        grid_ids = [item[0] for item in db.query(ImageGrid.id).filter(ImageGrid.listing_product_id.in_(listing_ids)).all()]
        if grid_ids:
            db.query(ImageGridItem).filter(ImageGridItem.grid_id.in_(grid_ids)).delete(synchronize_session=False)
        db.query(ProductImage).filter(ProductImage.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(Sku).filter(Sku.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(ImageGrid).filter(ImageGrid.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(ListingProduct).filter(ListingProduct.id.in_(listing_ids)).delete(synchronize_session=False)

    db.query(ProductAnalysis).filter(ProductAnalysis.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.query(CategoryMatch).filter(CategoryMatch.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.query(MutationCandidate).filter(MutationCandidate.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.delete(product)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def clear_raw_products(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> Response:
    query = db.query(RawProduct.id)
    if status_filter:
        query = query.filter(RawProduct.status == status_filter)
    raw_product_ids = [item[0] for item in query.all()]
    if not raw_product_ids:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    for raw_product_id in raw_product_ids:
        _delete_raw_product_cascade(db, raw_product_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _coerce_price(value: float | str | None) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    filtered = "".join(char for char in text if char.isdigit() or char == ".")
    if not filtered:
        return None
    try:
        return float(filtered)
    except ValueError:
        return None


def _find_existing_raw_product(db: Session, payload: ExtensionRawProductCreateRequest) -> RawProduct | None:
    if payload.platform and payload.url:
        existing = (
            db.query(RawProduct)
            .filter(RawProduct.source_platform == payload.platform, RawProduct.source_url == payload.url)
            .order_by(RawProduct.id.desc())
            .first()
        )
        if existing is not None:
            return existing

    candidates = db.query(RawProduct).order_by(RawProduct.id.desc()).all()
    for candidate in candidates:
        try:
            attributes = json.loads(candidate.raw_attributes_json or "{}")
        except json.JSONDecodeError:
            attributes = {}
        if payload.platformSku and attributes.get("platform_sku") == payload.platformSku:
            return candidate
        if payload.sourceId and payload.platform and attributes.get("source_id") == payload.sourceId and candidate.source_platform == payload.platform:
            return candidate
    return None


def _delete_raw_product_cascade(db: Session, raw_product_id: int) -> None:
    product = db.get(RawProduct, raw_product_id)
    if product is None:
        return

    listing_ids = [item[0] for item in db.query(ListingProduct.id).filter(ListingProduct.raw_product_id == raw_product_id).all()]
    if listing_ids:
        grid_ids = [item[0] for item in db.query(ImageGrid.id).filter(ImageGrid.listing_product_id.in_(listing_ids)).all()]
        if grid_ids:
            db.query(ImageGridItem).filter(ImageGridItem.grid_id.in_(grid_ids)).delete(synchronize_session=False)
        db.query(ProductImage).filter(ProductImage.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(Sku).filter(Sku.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(ImageGrid).filter(ImageGrid.listing_product_id.in_(listing_ids)).delete(synchronize_session=False)
        db.query(ListingProduct).filter(ListingProduct.id.in_(listing_ids)).delete(synchronize_session=False)

    db.query(ProductAnalysis).filter(ProductAnalysis.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.query(CategoryMatch).filter(CategoryMatch.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.query(MutationCandidate).filter(MutationCandidate.raw_product_id == raw_product_id).delete(synchronize_session=False)
    db.delete(product)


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
