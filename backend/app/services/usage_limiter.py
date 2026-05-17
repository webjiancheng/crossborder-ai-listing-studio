from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import Float, func, select
from sqlalchemy.orm import Session

from app.models.database import UsageRecord
from app.schemas.membership import MembershipRules, normalize_rules_payload


class UsageLimitExceededError(PermissionError):
    pass


@dataclass(frozen=True)
class UsageLimiter:
    rules: MembershipRules

    @classmethod
    def from_rules(cls, rules: MembershipRules | str | dict) -> "UsageLimiter":
        return cls(rules=normalize_rules_payload(rules))

    def get_daily_limit(self, usage_type: str) -> int | None:
        return self.rules.limit_for(usage_type)

    def get_used_today(self, db: Session, user_id: int, usage_type: str, today: date | None = None) -> float:
        today_value = (today or date.today()).isoformat()
        stmt = (
            select(func.coalesce(func.sum(UsageRecord.usage_amount.cast(Float)), 0.0))
            .where(UsageRecord.user_id == user_id)
            .where(UsageRecord.usage_type == usage_type)
            .where(func.date(UsageRecord.created_at) == today_value)
        )
        return float(db.execute(stmt).scalar_one())

    def check(self, db: Session, user_id: int, usage_type: str, amount: float = 1.0, today: date | None = None) -> None:
        limit = self.get_daily_limit(usage_type)
        if limit is None:
            return
        used = self.get_used_today(db, user_id, usage_type, today=today)
        if used + amount > float(limit):
            raise UsageLimitExceededError(f"usage_type '{usage_type}' exceeds daily limit ({used + amount} > {limit})")

    def consume(
        self,
        db: Session,
        user_id: int,
        usage_type: str,
        amount: float = 1.0,
        related_resource_type: str | None = None,
        related_resource_id: int | None = None,
        metadata_json: str | None = None,
    ) -> UsageRecord:
        self.check(db, user_id=user_id, usage_type=usage_type, amount=amount)
        record = UsageRecord(
            user_id=user_id,
            usage_type=usage_type,
            usage_amount=amount,
            related_resource_type=related_resource_type,
            related_resource_id=related_resource_id,
            metadata_json=metadata_json,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

