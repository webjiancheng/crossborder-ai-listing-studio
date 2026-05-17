from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.database import ExportFieldConfig
from app.schemas.export_field_config import ExportFieldConfigResponse


TEMU_NON_APPAREL_FIELD_CONFIGS: list[dict[str, object]] = [
    {
        "field_key": "category_id",
        "field_label": "Category ID",
        "source_entity": "category_match",
        "source_path": "category_match.category_id",
        "data_type": "string",
        "required": True,
        "default_value": "",
        "validator_rule": "not_empty",
        "display_order": 1,
    },
    {
        "field_key": "product_title_cn",
        "field_label": "Product Title CN",
        "source_entity": "listing",
        "source_path": "listing.title_cn",
        "data_type": "string",
        "required": True,
        "default_value": "",
        "transform_rule": "trim|max_length:200",
        "validator_rule": "not_empty",
        "display_order": 2,
    },
    {
        "field_key": "product_title_en",
        "field_label": "Product Title EN",
        "source_entity": "listing",
        "source_path": "listing.title_en",
        "data_type": "string",
        "required": False,
        "default_value": "",
        "transform_rule": "trim|max_length:200",
        "display_order": 3,
    },
    {
        "field_key": "product_description",
        "field_label": "Product Description",
        "source_entity": "listing",
        "source_path": "listing.description",
        "data_type": "text",
        "required": False,
        "default_value": "",
        "transform_rule": "trim",
        "display_order": 4,
    },
    {
        "field_key": "platform_sku",
        "field_label": "Platform SKU",
        "source_entity": "sku",
        "source_path": "sku.sku_code",
        "data_type": "string",
        "required": False,
        "default_value": "",
        "transform_rule": "trim",
        "display_order": 5,
    },
    {
        "field_key": "suggested_price_cny",
        "field_label": "Suggested Price (CNY)",
        "source_entity": "sku",
        "source_path": "sku.suggested_price",
        "data_type": "number",
        "required": False,
        "default_value": "0",
        "validator_rule": "number_min:0",
        "display_order": 6,
    },
    {
        "field_key": "stock",
        "field_label": "Stock",
        "source_entity": "sku",
        "source_path": "sku.stock",
        "data_type": "integer",
        "required": False,
        "default_value": "0",
        "validator_rule": "integer_min:0",
        "display_order": 7,
    },
    {
        "field_key": "package_list",
        "field_label": "Package List",
        "source_entity": "listing",
        "source_path": "listing.package_list_json",
        "data_type": "text",
        "required": False,
        "default_value": "",
        "transform_rule": "join_lines",
        "display_order": 8,
    },
    {
        "field_key": "source_url",
        "field_label": "Source URL",
        "source_entity": "raw",
        "source_path": "raw.source_url",
        "data_type": "string",
        "required": False,
        "default_value": "",
        "validator_rule": "url_required",
        "display_order": 9,
    },
]


@dataclass(frozen=True)
class ExportFieldService:
    def normalize_template_code(self, platform: str, template_code: str) -> str:
        if platform == "temu" and template_code == "default":
            return "non_apparel"
        return template_code

    def ensure_builtin_configs(self, db: Session) -> list[ExportFieldConfig]:
        existing = (
            db.query(ExportFieldConfig)
            .filter(
                ExportFieldConfig.platform == "temu",
                ExportFieldConfig.template_code == "non_apparel",
            )
            .all()
        )
        if existing:
            return sorted(existing, key=lambda item: (item.display_order, item.id))

        created: list[ExportFieldConfig] = []
        for item in TEMU_NON_APPAREL_FIELD_CONFIGS:
            row = ExportFieldConfig(
                platform="temu",
                template_code="non_apparel",
                enabled=True,
                condition_required=None,
                **item,
            )
            db.add(row)
            created.append(row)
        db.commit()
        for item in created:
            db.refresh(item)
        return created

    def list_configs(self, db: Session, *, platform: str, template_code: str) -> list[ExportFieldConfigResponse]:
        template_code = self.normalize_template_code(platform, template_code)
        if platform == "temu" and template_code == "non_apparel":
            self.ensure_builtin_configs(db)

        rows = (
            db.query(ExportFieldConfig)
            .filter(
                ExportFieldConfig.platform == platform,
                ExportFieldConfig.template_code == template_code,
                ExportFieldConfig.enabled == True,  # noqa: E712
            )
            .order_by(ExportFieldConfig.display_order.asc(), ExportFieldConfig.id.asc())
            .all()
        )
        return [self._to_response(item) for item in rows]

    def _to_response(self, item: ExportFieldConfig) -> ExportFieldConfigResponse:
        return ExportFieldConfigResponse(
            id=item.id,
            platform=item.platform,
            template_code=item.template_code,
            field_key=item.field_key,
            field_label=item.field_label,
            source_entity=item.source_entity,
            source_path=item.source_path,
            data_type=item.data_type,
            required=item.required,
            condition_required=item.condition_required,
            default_value=item.default_value,
            transform_rule=item.transform_rule,
            validator_rule=item.validator_rule,
            display_order=item.display_order,
            enabled=item.enabled,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
