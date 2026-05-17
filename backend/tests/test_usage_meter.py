import os
import tempfile
import unittest
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.core.errors import AppError
from app.models.database import MembershipPlan, UsageRecord, User
from app.services import MembershipService, UsageService


class UsageMeterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.membership = MembershipService()
        self.usage = UsageService(membership=self.membership)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_check_limit_blocks_over_quota(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            user = User(username="quota", membership_plan_id=free_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)

            for _ in range(20):
                self.usage.record_usage(session, user_id=user.id, usage_type="product_collect", amount=1)

            with self.assertRaises(PermissionError):
                self.usage.check_limit(session, user_id=user.id, usage_type="product_collect", amount=1)

    def test_estimate_task_usage_from_items(self) -> None:
        amount = self.usage.estimate_task_usage("product_collect", context={"items": [1, 2, 3]})
        self.assertEqual(3.0, amount)

    def test_authorize_action_blocks_feature_and_can_bypass_quota_with_own_key(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            pro_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "pro")).scalar_one()

            free_user = User(username="free-user", membership_plan_id=free_plan.id, status="active")
            pro_user = User(username="pro-user", membership_plan_id=pro_plan.id, status="active")
            session.add_all([free_user, pro_user])
            session.commit()
            session.refresh(free_user)
            session.refresh(pro_user)

            with self.assertRaises(AppError) as ctx:
                self.usage.authorize_action(
                    session,
                    user_id=free_user.id,
                    feature_key="can_use_light_mutation",
                    usage_type="mutation_product",
                    amount=1.0,
                )
            self.assertEqual("membership_feature_blocked", ctx.exception.code)

            self.usage.authorize_action(
                session,
                user_id=pro_user.id,
                feature_key="can_use_fine_operation",
                usage_type="text_ai_call",
                amount=5.0,
                use_own_api_key=True,
            )
            record = self.usage.record_task_usage(
                session,
                user_id=pro_user.id,
                usage_type="text_ai_call",
                amount=5.0,
                related_resource_type="listing_product",
                related_resource_id=99,
                use_own_api_key=True,
            )
            self.assertEqual(0.0, record.usage_amount)
            self.assertEqual(True, json.loads(record.metadata_json)["use_own_api_key"])

            used = session.execute(select(UsageRecord).where(UsageRecord.user_id == pro_user.id)).scalars().all()
            self.assertEqual(1, len(used))


if __name__ == "__main__":
    unittest.main()
