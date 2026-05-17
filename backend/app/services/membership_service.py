from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.database import MembershipPlan, User
from app.schemas.membership import MembershipRules


class UnknownPlanError(ValueError):
    pass


@dataclass(frozen=True)
class ResolvedMembership:
    plan_key: str
    rules: MembershipRules


DEFAULT_MEMBERSHIP_PLANS: dict[str, dict[str, object]] = {
    "free": {
        "plan_name": "Free",
        "rules": MembershipRules(
            limits={
                "product_collect": 20,
                "text_ai_call": 50,
                "vision_ai_call": 0,
                "image_ai_call": 0,
                "export_job": 0,
                "mutation_product": 0,
            },
            features={
                "can_use_fine_operation": True,
                "can_use_light_mutation": False,
                "can_use_deep_mutation": False,
                "can_custom_prompt": False,
                "can_custom_model": False,
                "can_use_local_model": False,
                "can_batch_export": False,
                "can_use_team_features": False,
                "deep_mutation": False,
                "custom_prompt": False,
                "custom_model_api": False,
                "local_model": False,
                "team_share": False,
                "batch_tasks": False,
                "template_manage": False,
            },
        ),
    },
    "basic": {
        "plan_name": "Basic",
        "rules": MembershipRules(
            limits={
                "product_collect": 200,
                "text_ai_call": 500,
                "vision_ai_call": 0,
                "image_ai_call": 0,
                "export_job": 0,
                "mutation_product": 20,
            },
            features={
                "can_use_fine_operation": True,
                "can_use_light_mutation": True,
                "can_use_deep_mutation": False,
                "can_custom_prompt": False,
                "can_custom_model": False,
                "can_use_local_model": False,
                "can_batch_export": False,
                "can_use_team_features": False,
                "deep_mutation": False,
                "custom_prompt": False,
                "custom_model_api": False,
                "local_model": False,
                "team_share": False,
                "batch_tasks": False,
                "template_manage": False,
            },
        ),
    },
    "pro": {
        "plan_name": "Pro",
        "rules": MembershipRules(
            limits={
                "product_collect": None,
                "text_ai_call": None,
                "vision_ai_call": None,
                "image_ai_call": None,
                "export_job": None,
                "mutation_product": None,
            },
            features={
                "can_use_fine_operation": True,
                "can_use_light_mutation": True,
                "can_use_deep_mutation": True,
                "can_custom_prompt": True,
                "can_custom_model": True,
                "can_use_local_model": True,
                "can_batch_export": True,
                "can_use_team_features": False,
                "deep_mutation": True,
                "custom_prompt": True,
                "custom_model_api": True,
                "local_model": True,
                "team_share": False,
                "batch_tasks": True,
                "template_manage": True,
            },
        ),
    },
    "team": {
        "plan_name": "Team",
        "rules": MembershipRules(
            limits={
                "product_collect": None,
                "text_ai_call": None,
                "vision_ai_call": None,
                "image_ai_call": None,
                "export_job": None,
                "mutation_product": None,
            },
            features={
                "can_use_fine_operation": True,
                "can_use_light_mutation": True,
                "can_use_deep_mutation": True,
                "can_custom_prompt": True,
                "can_custom_model": True,
                "can_use_local_model": True,
                "can_batch_export": True,
                "can_use_team_features": True,
                "deep_mutation": True,
                "custom_prompt": True,
                "custom_model_api": True,
                "local_model": True,
                "team_share": True,
                "batch_tasks": True,
                "template_manage": True,
            },
        ),
    },
    "private": {
        "plan_name": "Private",
        "rules": MembershipRules(
            limits={
                "product_collect": None,
                "text_ai_call": None,
                "vision_ai_call": None,
                "image_ai_call": None,
                "export_job": None,
                "mutation_product": None,
            },
            features={
                "can_use_fine_operation": True,
                "can_use_light_mutation": True,
                "can_use_deep_mutation": True,
                "can_custom_prompt": True,
                "can_custom_model": True,
                "can_use_local_model": True,
                "can_batch_export": True,
                "can_use_team_features": True,
                "deep_mutation": True,
                "custom_prompt": True,
                "custom_model_api": True,
                "local_model": True,
                "team_share": True,
                "batch_tasks": True,
                "template_manage": True,
                "offline_license": True,
                "private_deploy": True,
            },
        ),
    },
}


class MembershipService:
    def ensure_default_plans(self, db: Session) -> None:
        existing = {
            row.plan_key
            for row in db.execute(select(MembershipPlan.plan_key).where(MembershipPlan.is_active == True)).all()  # noqa: E712
            if row.plan_key
        }
        changed = False
        for plan_key, spec in DEFAULT_MEMBERSHIP_PLANS.items():
            if plan_key in existing:
                continue
            rules: MembershipRules = spec["rules"]  # type: ignore[assignment]
            db.add(
                MembershipPlan(
                    plan_key=plan_key,
                    plan_name=str(spec["plan_name"]),
                    rules_json=rules.to_json(),
                    is_active=True,
                )
            )
            changed = True
        if changed:
            db.commit()

    def resolve_user_membership(self, db: Session, user_id: int) -> ResolvedMembership:
        user = db.get(User, user_id)
        if user is None:
            raise ValueError(f"user {user_id} not found")

        if user.membership_plan_id is None:
            return self._resolve_plan_key(db, "free")

        plan = db.get(MembershipPlan, user.membership_plan_id)
        if plan is None or not plan.plan_key:
            return self._resolve_plan_key(db, "free")
        return ResolvedMembership(plan_key=plan.plan_key, rules=MembershipRules.from_json(plan.rules_json))

    def _resolve_plan_key(self, db: Session, plan_key: str) -> ResolvedMembership:
        spec = DEFAULT_MEMBERSHIP_PLANS.get(plan_key)
        if spec is None:
            raise UnknownPlanError(f"unknown plan_key: {plan_key}")

        plan = db.execute(select(MembershipPlan).where(MembershipPlan.plan_key == plan_key)).scalar_one_or_none()
        if plan is None:
            self.ensure_default_plans(db)
            plan = db.execute(select(MembershipPlan).where(MembershipPlan.plan_key == plan_key)).scalar_one_or_none()
        if plan is None:
            rules: MembershipRules = spec["rules"]  # type: ignore[assignment]
            return ResolvedMembership(plan_key=plan_key, rules=rules)
        return ResolvedMembership(plan_key=plan_key, rules=MembershipRules.from_json(plan.rules_json))
