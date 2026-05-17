from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from openpyxl import Workbook
from sqlalchemy.orm import Session

from app.models.database import ExportJob, ListingProduct, RawProduct, Sku


class RequiredFieldMissingError(ValueError):
    pass


def _safe_getattr(obj: object, name: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(name)
    return getattr(obj, name, None)


def resolve_source_path(
    *,
    listing: ListingProduct | None,
    raw_product: RawProduct | None,
    skus: list[Sku],
    source_path: str,
) -> Any:
    root_name, _, remainder = source_path.partition(".")
    if not remainder:
        return None

    if root_name == "listing":
        current: Any = listing
    elif root_name == "raw":
        current = raw_product
    elif root_name == "sku":
        current = skus[0] if skus else None
    else:
        return None

    for part in remainder.split("."):
        current = _safe_getattr(current, part)
        if current is None:
            return None
    return current


DEFAULT_MAPPING: list[dict[str, Any]] = [
    {"template_column": "category_id", "source_path": "listing.category_id", "required": True},
    {"template_column": "title_cn", "source_path": "listing.title_cn", "required": True},
    {"template_column": "source_url", "source_path": "raw.source_url", "required": False},
    {"template_column": "sku_code", "source_path": "sku.sku_code", "required": False},
    {"template_column": "suggested_price", "source_path": "sku.suggested_price", "required": False},
]


@dataclass(frozen=True)
class ExportService:
    export_dir: str = "./storage/exports"

    def export_listing_to_xlsx(
        self,
        db: Session,
        *,
        listing_product_id: int,
        platform: str,
        template_key: str,
        user_id: int | None = None,
        field_mappings: list[dict[str, Any]] | None = None,
    ) -> ExportJob:
        os.makedirs(self.export_dir, exist_ok=True)

        job = ExportJob(
            user_id=user_id,
            listing_product_id=listing_product_id,
            platform=platform,
            template_key=template_key,
            export_path=None,
            status="pending",
            error_message=None,
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        try:
            export_path = self._generate_xlsx(
                db,
                listing_product_id=listing_product_id,
                platform=platform,
                template_key=template_key,
                field_mappings=field_mappings,
            )
            job.export_path = export_path
            job.status = "success"
            job.error_message = None
            db.commit()
            db.refresh(job)
            return job
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.error_message = str(exc)
            db.commit()
            db.refresh(job)
            raise

    def _generate_xlsx(
        self,
        db: Session,
        *,
        listing_product_id: int,
        platform: str,
        template_key: str,
        field_mappings: list[dict[str, Any]] | None,
    ) -> str:
        listing = db.get(ListingProduct, listing_product_id)
        if listing is None:
            raise ValueError(f"listing_product {listing_product_id} not found")

        raw_product = db.get(RawProduct, listing.raw_product_id)
        skus = db.query(Sku).filter(Sku.listing_product_id == listing_product_id).order_by(Sku.id.asc()).all()

        mappings = field_mappings or DEFAULT_MAPPING
        headers: list[str] = []
        values: list[Any] = []
        for mapping in mappings:
            column = str(mapping.get("template_column") or "").strip()
            source_path = str(mapping.get("source_path") or "").strip()
            required = bool(mapping.get("required", False))
            if not column or not source_path:
                continue
            value = resolve_source_path(
                listing=listing,
                raw_product=raw_product,
                skus=skus,
                source_path=source_path,
            )
            if required and (value is None or (isinstance(value, str) and not value.strip())):
                raise RequiredFieldMissingError(f"required field missing: {column} ({source_path})")
            headers.append(column)
            values.append(value)

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = f"{platform}_{template_key}"
        sheet.append(headers)
        sheet.append(values)

        filename = f"{platform}_{template_key}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}.xlsx"
        export_path = os.path.join(self.export_dir, filename)
        workbook.save(export_path)
        return export_path
