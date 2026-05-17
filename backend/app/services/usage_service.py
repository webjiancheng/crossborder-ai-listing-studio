from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import UsageRecord
from app.services.membership_service import MembershipService
from app.services.usage_limiter import UsageLimiter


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

