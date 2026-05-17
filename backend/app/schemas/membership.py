from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class MembershipRules(BaseModel):
    limits: dict[str, int | None] = Field(default_factory=dict)
    features: dict[str, bool] = Field(default_factory=dict)

    @classmethod
    def from_json(cls, raw: str | None) -> "MembershipRules":
        if not raw:
            return cls()
        return cls.model_validate_json(raw)

    def limit_for(self, usage_type: str) -> int | None:
        return self.limits.get(usage_type)

    def feature_enabled(self, feature_key: str) -> bool:
        return bool(self.features.get(feature_key, False))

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

