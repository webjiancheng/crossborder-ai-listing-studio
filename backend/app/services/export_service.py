from __future__ import annotations

import json
import os
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from openpyxl import Workbook
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import CategoryMatch, ExportJob, ListingProduct, ProductAnalysis, ProductImage, RawProduct, Sku
from app.services.export_field_service import ExportFieldService
from app.services.usage_service import UsageService


class RequiredFieldMissingError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="export_required_field_missing",
            message=message,
            status_code=400,
            details=details,
        )


@dataclass(frozen=True)
class ExportValidationIssue:
    severity: str
    field_key: str
    field_label: str
    source_path: str
    message: str
    listing_product_id: int
    sku_id: int | None = None
    sku_code: str | None = None
    suggestion: str | None = None


@dataclass(frozen=True)
class PreparedExportPayload:
    headers: list[str]
    values: list[Any]
    resolved_values: dict[str, Any]
    issues: list[ExportValidationIssue]
    sku_count: int
    product_count: int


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
    analysis: ProductAnalysis | None,
    category_match: CategoryMatch | None,
    skus: list[Sku],
    images: list[ProductImage],
    settings: dict[str, Any] | None,
    custom: dict[str, Any] | None,
    source_path: str,
) -> Any:
    root_name, _, remainder = source_path.partition(".")
    if not remainder:
        return None

    if root_name == "listing":
        current: Any = listing
    elif root_name == "raw":
        current = raw_product
    elif root_name == "analysis":
        current = _analysis_payload(analysis)
    elif root_name == "category":
        current = category_match
    elif root_name == "category_match":
        current = category_match
    elif root_name == "sku":
        current = skus[0] if skus else None
    elif root_name == "images":
        current = _build_images_payload(images)
    elif root_name == "settings":
        current = settings or {}
    elif root_name == "custom":
        current = custom or {}
    else:
        return None

    for part in remainder.split("."):
        current = _safe_getattr(current, part)
        if current is None:
            return None
    return current


def apply_transform_rules(value: Any, transform_rule: str) -> Any:
    transformed = value
    for rule in [item.strip() for item in transform_rule.split("|") if item.strip()]:
        if rule == "trim":
            transformed = transformed.strip() if isinstance(transformed, str) else transformed
        elif rule == "join_lines":
            transformed = "\n".join(str(item) for item in transformed) if isinstance(transformed, list) else transformed
        elif rule == "join_comma":
            transformed = ", ".join(str(item) for item in transformed) if isinstance(transformed, list) else transformed
        elif rule == "round_2":
            transformed = round(float(transformed), 2) if transformed not in (None, "") else transformed
        elif rule == "round_int":
            transformed = int(round(float(transformed))) if transformed not in (None, "") else transformed
        elif rule.startswith("default_if_empty:"):
            default_value = rule.split(":", maxsplit=1)[1]
            if transformed in (None, "", []):
                transformed = default_value
        elif rule == "map_yes_no":
            transformed = "Yes" if bool(transformed) else "No"
        elif rule.startswith("max_length:"):
            limit = int(rule.split(":", maxsplit=1)[1])
            if transformed is not None:
                transformed = str(transformed)[:limit]
        elif rule == "url_lines_max_10":
            if isinstance(transformed, list):
                transformed = "\n".join(str(item) for item in transformed[:10])
            elif isinstance(transformed, str):
                lines = [line for line in transformed.splitlines() if line.strip()]
                transformed = "\n".join(lines[:10])
    return transformed


def validate_field_rules(
    *,
    field_label: str,
    field_key: str,
    value: Any,
    validator_rule: str,
    resolved_values: dict[str, Any],
) -> None:
    for rule in [item.strip() for item in validator_rule.split("|") if item.strip()]:
        if rule == "not_empty":
            if value is None or (isinstance(value, str) and not value.strip()) or value == []:
                raise AppError(
                    code="export_validator_failed",
                    message=f"validator failed for {field_label}: not_empty",
                    status_code=400,
                    details={"field_key": field_key, "validator_rule": rule},
                )
        elif rule.startswith("number_min:") and value not in (None, ""):
            minimum = float(rule.split(":", maxsplit=1)[1])
            if float(value) < minimum:
                raise AppError(
                    code="export_validator_failed",
                    message=f"validator failed for {field_label}: number_min",
                    status_code=400,
                    details={"field_key": field_key, "validator_rule": rule},
                )
        elif rule.startswith("integer_min:") and value not in (None, ""):
            minimum = int(rule.split(":", maxsplit=1)[1])
            if int(float(value)) < minimum:
                raise AppError(
                    code="export_validator_failed",
                    message=f"validator failed for {field_label}: integer_min",
                    status_code=400,
                    details={"field_key": field_key, "validator_rule": rule},
                )
        elif rule == "url_required" and value not in (None, ""):
            if not re.match(r"^https?://", str(value)):
                raise AppError(
                    code="export_validator_failed",
                    message=f"validator failed for {field_label}: url_required",
                    status_code=400,
                    details={"field_key": field_key, "validator_rule": rule},
                )
        elif rule.startswith("max_images:"):
            maximum = int(rule.split(":", maxsplit=1)[1])
            image_count = len(value) if isinstance(value, list) else len([line for line in str(value).splitlines() if line.strip()]) if value not in (None, "") else 0
            if image_count > maximum:
                raise AppError(
                    code="export_validator_failed",
                    message=f"validator failed for {field_label}: max_images",
                    status_code=400,
                    details={"field_key": field_key, "validator_rule": rule},
                )
        elif rule.startswith("required_if:"):
            condition = rule.split(":", maxsplit=1)[1]
            dependency_key, expected_value = condition.split("=", maxsplit=1)
            if str(resolved_values.get(dependency_key, "")) == expected_value and value in (None, "", []):
                raise RequiredFieldMissingError(
                    f"required field missing: {field_label} ({field_key})",
                    details={"field_key": field_key, "validator_rule": rule},
                )


def _analysis_payload(analysis: ProductAnalysis | None) -> dict[str, Any] | None:
    if analysis is None or not analysis.product_dna_json:
        return None
    try:
        payload = json.loads(analysis.product_dna_json)
    except json.JSONDecodeError:
        return None
    wrapped = {"product_dna": payload}
    wrapped.update(payload)
    wrapped["visual_attributes"] = _parse_json_text(analysis.visual_attributes_json)
    wrapped["text_attributes"] = _parse_json_text(analysis.text_attributes_json)
    wrapped["sku_attributes"] = _parse_json_text(analysis.sku_attributes_json)
    return wrapped


def _parse_json_text(raw: str | None) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _build_images_payload(images: list[ProductImage]) -> dict[str, Any]:
    carousel_urls = [item.image_path for item in images if item.image_path and item.image_type == "carousel"]
    material_image = next((item.image_path for item in images if item.image_path and item.image_type == "material"), None)
    return {
        "carousel_urls": carousel_urls,
        "material_image": material_image,
    }

@dataclass(frozen=True)
class ExportService:
    export_dir: str = "./storage/exports"
    field_service: ExportFieldService = ExportFieldService()
    usage_service: UsageService = UsageService()

    def export_listing_to_xlsx(
        self,
        db: Session,
        *,
        listing_product_id: int,
        platform: str,
        template_key: str,
        user_id: int | None = None,
        field_mappings: list[dict[str, Any]] | None = None,
        settings: dict[str, Any] | None = None,
        custom: dict[str, Any] | None = None,
        user_id_for_guard: int | None = None,
    ) -> ExportJob:
        os.makedirs(self.export_dir, exist_ok=True)
        self.usage_service.authorize_action(
            db,
            user_id=user_id_for_guard or user_id,
            feature_key="can_batch_export",
            usage_type="export_job",
            amount=1.0,
            use_own_api_key=False,
        )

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
            payload = self._prepare_export_payload(
                db,
                listing_product_id=listing_product_id,
                platform=platform,
                template_key=template_key,
                field_mappings=field_mappings,
                settings=settings,
                custom=custom,
            )
            blocking_issues = [item for item in payload.issues if item.severity == "error"]
            if blocking_issues:
                raise AppError(
                    code="export_validation_failed",
                    message=f"export validation failed with {len(blocking_issues)} blocking issue(s)",
                    status_code=400,
                    details={
                        "listing_product_id": listing_product_id,
                        "issues": [asdict(item) for item in payload.issues],
                    },
                )
            export_path = self._write_xlsx(
                headers=payload.headers,
                values=payload.values,
                platform=platform,
                template_key=template_key,
            )
            listing = db.get(ListingProduct, listing_product_id)
            raw_product = db.get(RawProduct, listing.raw_product_id) if listing is not None else None
            job.export_path = export_path
            job.status = "success"
            job.error_message = None
            if listing is not None:
                listing.status = "exported"
            if raw_product is not None:
                raw_product.status = "exported"
            db.commit()
            db.refresh(job)
            self.usage_service.record_task_usage(
                db,
                user_id=user_id_for_guard or user_id,
                usage_type="export_job",
                amount=1.0,
                related_resource_type="export_job",
                related_resource_id=job.id,
            )
            return job
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.error_message = str(exc)
            db.commit()
            db.refresh(job)
            raise

    def preview_export_listing(
        self,
        db: Session,
        *,
        listing_product_id: int,
        platform: str,
        template_key: str,
        field_mappings: list[dict[str, Any]] | None = None,
        settings: dict[str, Any] | None = None,
        custom: dict[str, Any] | None = None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_batch_export",
            usage_type="export_job",
            amount=1.0,
            use_own_api_key=False,
        )
        payload = self._prepare_export_payload(
            db,
            listing_product_id=listing_product_id,
            platform=platform,
            template_key=template_key,
            field_mappings=field_mappings,
            settings=settings,
            custom=custom,
        )
        return {
            "listing_product_id": listing_product_id,
            "platform": platform,
            "template_key": template_key,
            "product_count": payload.product_count,
            "sku_count": payload.sku_count,
            "missing_fields": [item.field_label for item in payload.issues if item.severity == "error"],
            "risk_fields": [item.field_label for item in payload.issues if item.severity == "warning"],
            "export_columns": payload.headers,
            "issues": [asdict(item) for item in payload.issues],
            "sample_row": {
                header: value
                for header, value in zip(payload.headers, payload.values, strict=False)
            },
        }

    def _prepare_export_payload(
        self,
        db: Session,
        *,
        listing_product_id: int,
        platform: str,
        template_key: str,
        field_mappings: list[dict[str, Any]] | None,
        settings: dict[str, Any] | None,
        custom: dict[str, Any] | None,
    ) -> PreparedExportPayload:
        listing = db.get(ListingProduct, listing_product_id)
        if listing is None:
            raise AppError(
                code="listing_not_found",
                message=f"listing_product {listing_product_id} not found",
                status_code=404,
                details={"listing_product_id": listing_product_id},
            )

        raw_product = db.get(RawProduct, listing.raw_product_id)
        analysis = (
            db.query(ProductAnalysis)
            .filter(ProductAnalysis.raw_product_id == listing.raw_product_id)
            .order_by(ProductAnalysis.id.desc())
            .first()
        )
        category_match = (
            db.query(CategoryMatch)
            .filter(CategoryMatch.raw_product_id == listing.raw_product_id)
            .order_by(CategoryMatch.id.desc())
            .first()
        )
        skus = db.query(Sku).filter(Sku.listing_product_id == listing_product_id).order_by(Sku.id.asc()).all()
        images = (
            db.query(ProductImage)
            .filter(ProductImage.listing_product_id == listing_product_id)
            .order_by(ProductImage.id.asc())
            .all()
        )

        normalized_template_code = self.field_service.normalize_template_code(platform, template_key)
        mappings = field_mappings or [
            item.model_dump()
            for item in self.field_service.list_configs(
                db,
                platform=platform,
                template_code=normalized_template_code,
            )
        ]
        headers: list[str] = []
        values: list[Any] = []
        resolved_values: dict[str, Any] = {}
        issues: list[ExportValidationIssue] = []
        primary_sku = skus[0] if skus else None
        for mapping in mappings:
            column = str(mapping.get("field_label") or mapping.get("template_column") or "").strip()
            field_key = str(mapping.get("field_key") or column).strip()
            source_path = str(mapping.get("source_path") or "").strip()
            required = bool(mapping.get("required", False))
            default_value = mapping.get("default_value")
            transform_rule = str(mapping.get("transform_rule") or "").strip()
            validator_rule = str(mapping.get("validator_rule") or "").strip()
            if not column or not source_path:
                continue
            value = resolve_source_path(
                listing=listing,
                raw_product=raw_product,
                analysis=analysis,
                category_match=category_match,
                skus=skus,
                images=images,
                settings=settings,
                custom=custom,
                source_path=source_path,
            )
            if value in (None, "") and default_value not in (None, ""):
                value = default_value
            if transform_rule:
                value = apply_transform_rules(value, transform_rule)
            if required and (value is None or (isinstance(value, str) and not value.strip())):
                issues.append(
                    ExportValidationIssue(
                        severity="error",
                        field_key=field_key or column,
                        field_label=column,
                        source_path=source_path,
                        message=f"required field missing: {column}",
                        listing_product_id=listing_product_id,
                        sku_id=primary_sku.id if primary_sku else None,
                        sku_code=primary_sku.sku_code if primary_sku else None,
                        suggestion="fill the mapped source field or provide a default value",
                    )
                )
            elif value in (None, "", []):
                issues.append(
                    ExportValidationIssue(
                        severity="warning",
                        field_key=field_key or column,
                        field_label=column,
                        source_path=source_path,
                        message=f"optional field is empty: {column}",
                        listing_product_id=listing_product_id,
                        sku_id=primary_sku.id if primary_sku else None,
                        sku_code=primary_sku.sku_code if primary_sku else None,
                        suggestion="populate the field if the destination template expects richer data",
                    )
                )
            if validator_rule and value not in (None, "", []):
                try:
                    validate_field_rules(
                        field_label=column,
                        field_key=field_key or column,
                        value=value,
                        validator_rule=validator_rule,
                        resolved_values=resolved_values,
                    )
                except AppError as exc:
                    issues.append(
                        ExportValidationIssue(
                            severity="error",
                            field_key=field_key or column,
                            field_label=column,
                            source_path=source_path,
                            message=exc.message,
                            listing_product_id=listing_product_id,
                            sku_id=primary_sku.id if primary_sku else None,
                            sku_code=primary_sku.sku_code if primary_sku else None,
                            suggestion="check the mapped value against template validation rules",
                        )
                    )
            headers.append(column)
            values.append(value)
            resolved_values[field_key or column] = value
        return PreparedExportPayload(
            headers=headers,
            values=values,
            resolved_values=resolved_values,
            issues=issues,
            sku_count=len(skus),
            product_count=1,
        )

    def _write_xlsx(
        self,
        *,
        headers: list[str],
        values: list[Any],
        platform: str,
        template_key: str,
    ) -> str:
        normalized_template_code = self.field_service.normalize_template_code(platform, template_key)
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = f"{platform}_{normalized_template_code}"
        sheet.append(headers)
        sheet.append(values)

        filename = f"{platform}_{normalized_template_code}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}.xlsx"
        export_path = os.path.join(self.export_dir, filename)
        workbook.save(export_path)
        return export_path
