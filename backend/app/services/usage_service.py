from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import UsageRecord
from app.services.feature_gate import FeatureGate, FeatureNotAllowedError
from app.services.membership_service import MembershipService
from app.services.usage_limiter import UsageLimitExceededError, UsageLimiter


@dataclass(frozen=True)
class UsageService:
    membership: MembershipService = MembershipService()

    def estimate_task_usage(self, usage_type: str, context: dict[str, Any] | None = None) -> float:
        payload = context or {}
        if isinstance(payload.get("amount"), (int, float)):
            return float(payload["amount"])
        if isinstance(payload.get("count"), (int, float)):
            return float(payload["count"])
        items = payload.get("items")
        if isinstance(items, list):
            return float(len(items))
        return 1.0

    def check_limit(self, db: Session, user_id: int, usage_type: str, amount: float = 1.0) -> None:
        resolved = self.membership.resolve_user_membership(db, user_id=user_id)
        UsageLimiter.from_rules(resolved.rules).check(db, user_id=user_id, usage_type=usage_type, amount=amount)

    def authorize_action(
        self,
        db: Session,
        *,
        user_id: int | None,
        feature_key: str,
        usage_type: str,
        amount: float = 1.0,
        use_own_api_key: bool = False,
    ) -> dict[str, Any]:
        if user_id is None:
            return {
                "allowed": True,
                "feature_key": feature_key,
                "usage_type": usage_type,
                "amount": amount,
                "skipped": True,
            }

        resolved = self.membership.resolve_user_membership(db, user_id=user_id)
        gate = FeatureGate.from_rules(resolved.rules)
        limiter = UsageLimiter.from_rules(resolved.rules)
        limit = limiter.get_daily_limit(usage_type)
        used = limiter.get_used_today(db, user_id=user_id, usage_type=usage_type)
        remaining = None if limit is None else max(float(limit) - used, 0.0)
        try:
            gate.require(feature_key)
        except FeatureNotAllowedError as exc:
            raise AppError(
                code="membership_feature_blocked",
                message=str(exc),
                status_code=403,
                details={
                    "user_id": user_id,
                    "plan_key": resolved.plan_key,
                    "feature_key": feature_key,
                    "upgrade_suggestion": self._build_upgrade_suggestion(feature_key),
                },
            ) from exc

        if use_own_api_key:
            custom_gate = FeatureGate.from_rules(resolved.rules)
            try:
                custom_gate.require("can_custom_model")
            except FeatureNotAllowedError as exc:
                raise AppError(
                    code="membership_feature_blocked",
                    message=str(exc),
                    status_code=403,
                    details={
                        "user_id": user_id,
                        "plan_key": resolved.plan_key,
                        "feature_key": "can_custom_model",
                        "upgrade_suggestion": self._build_upgrade_suggestion("can_custom_model"),
                    },
                ) from exc
        else:
            try:
                limiter.check(db, user_id=user_id, usage_type=usage_type, amount=amount)
            except UsageLimitExceededError as exc:
                raise AppError(
                    code="usage_limit_exceeded",
                    message=str(exc),
                    status_code=403,
                    details={
                        "user_id": user_id,
                        "plan_key": resolved.plan_key,
                        "usage_type": usage_type,
                        "current_usage": used,
                        "requested_amount": amount,
                        "limit": limit,
                        "remaining": remaining,
                        "upgrade_suggestion": self._build_upgrade_suggestion(usage_type),
                    },
                ) from exc

        return {
            "allowed": True,
            "plan_key": resolved.plan_key,
            "feature_key": feature_key,
            "usage_type": usage_type,
            "current_usage": used,
            "requested_amount": amount,
            "limit": limit,
            "remaining": remaining,
            "use_own_api_key": use_own_api_key,
        }

    def record_usage(
        self,
        db: Session,
        user_id: int,
        usage_type: str,
        amount: float = 1.0,
        related_resource_type: str | None = None,
        related_resource_id: int | None = None,
        metadata_json: str | None = None,
    ) -> UsageRecord:
        resolved = self.membership.resolve_user_membership(db, user_id=user_id)
        return UsageLimiter.from_rules(resolved.rules).consume(
            db,
            user_id=user_id,
            usage_type=usage_type,
            amount=amount,
            related_resource_type=related_resource_type,
            related_resource_id=related_resource_id,
            metadata_json=metadata_json,
        )

    def record_task_usage(
        self,
        db: Session,
        *,
        user_id: int | None,
        usage_type: str,
        amount: float,
        related_resource_type: str | None = None,
        related_resource_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> UsageRecord | None:
        if user_id is None:
            return None
        if use_own_api_key:
            record = UsageRecord(
                user_id=user_id,
                usage_type=usage_type,
                usage_amount=0.0,
                related_resource_type=related_resource_type,
                related_resource_id=related_resource_id,
                metadata_json=json.dumps(
                    {"use_own_api_key": True, "requested_amount": amount},
                    ensure_ascii=False,
                ),
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        return self.record_usage(
            db,
            user_id=user_id,
            usage_type=usage_type,
            amount=amount,
            related_resource_type=related_resource_type,
            related_resource_id=related_resource_id,
        )

    def _build_upgrade_suggestion(self, capability: str) -> str:
        if capability in {"image_ai_call", "can_use_light_mutation"}:
            return "upgrade to Basic or above for mutation and image features"
        if capability in {"export_job", "can_batch_export"}:
            return "upgrade to Pro or above for export access"
        if capability in {"can_custom_model"}:
            return "upgrade to Pro or above to use your own API key"
        return "upgrade your membership plan for higher limits and unlocked features"
