from __future__ import annotations

from dataclasses import dataclass

from app.schemas.membership import MembershipRules, normalize_rules_payload


class FeatureNotAllowedError(PermissionError):
    pass


@dataclass(frozen=True)
class FeatureGate:
    rules: MembershipRules

    @classmethod
    def from_rules(cls, rules: MembershipRules | str | dict) -> "FeatureGate":
        return cls(rules=normalize_rules_payload(rules))

    def is_enabled(self, feature_key: str) -> bool:
        return self.rules.feature_enabled(feature_key)

    def require(self, feature_key: str) -> None:
        if not self.is_enabled(feature_key):
            raise FeatureNotAllowedError(f"feature '{feature_key}' is not enabled for current plan")

