from __future__ import annotations

from typing import Any, ClassVar

from pydantic import BaseModel, Field


class MembershipRules(BaseModel):
    limits: dict[str, int | None] = Field(default_factory=dict)
    features: dict[str, bool] = Field(default_factory=dict)

    FEATURE_ALIASES: ClassVar[dict[str, str]] = {
        "can_use_deep_mutation": "deep_mutation",
        "can_custom_prompt": "custom_prompt",
        "can_custom_model": "custom_model_api",
        "can_use_local_model": "local_model",
        "can_batch_export": "batch_tasks",
        "can_use_team_features": "team_share",
    }

    @classmethod
    def from_json(cls, raw: str | None) -> "MembershipRules":
        if not raw:
            return cls()
        return cls.model_validate_json(raw)

    def limit_for(self, usage_type: str) -> int | None:
        return self.limits.get(usage_type)

    def feature_enabled(self, feature_key: str) -> bool:
        if feature_key in self.features:
            return bool(self.features.get(feature_key, False))
        alias = self.FEATURE_ALIASES.get(feature_key)
        if alias:
            return bool(self.features.get(alias, False))
        return False

    def to_json(self) -> str:
        return self.model_dump_json()


def normalize_rules_payload(payload: Any) -> MembershipRules:
    if isinstance(payload, MembershipRules):
        return payload
    if isinstance(payload, str):
        return MembershipRules.from_json(payload)
    if isinstance(payload, dict):
        return MembershipRules.model_validate(payload)
    return MembershipRules()
