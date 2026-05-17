from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ExportFieldConfigResponse(BaseModel):
    id: int
    platform: str
    template_code: str
    field_key: str
    field_label: str
    source_entity: str | None
    source_path: str | None
    data_type: str | None
    required: bool
    condition_required: str | None
    default_value: str | None
    transform_rule: str | None
    validator_rule: str | None
    display_order: int
    enabled: bool
    created_at: datetime
    updated_at: datetime
