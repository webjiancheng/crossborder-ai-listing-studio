import os
import tempfile
import unittest

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import MembershipPlan, UsageRecord, User
from app.services import FeatureGate, MembershipService, UsageLimiter


class MembershipSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_sqlite_engine(f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}")
        Base.metadata.create_all(self.engine)
        self.membership = MembershipService()

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_default_plans_seeded(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            plan_count = session.scalar(select(func.count()).select_from(MembershipPlan))
            self.assertGreaterEqual(plan_count, 5)

            keys = {row[0] for row in session.execute(select(MembershipPlan.plan_key)).all()}
            self.assertIn("free", keys)
            self.assertIn("basic", keys)
            self.assertIn("pro", keys)
            self.assertIn("team", keys)
            self.assertIn("private", keys)

    def test_feature_gate_differs_by_plan(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            pro_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "pro")).scalar_one()

            self.assertFalse(FeatureGate.from_rules(free_plan.rules_json).is_enabled("deep_mutation"))
            self.assertTrue(FeatureGate.from_rules(pro_plan.rules_json).is_enabled("deep_mutation"))

    def test_usage_limiter_enforces_free_daily_collect(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            free_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "free")).scalar_one()
            user = User(username="alice", membership_plan_id=free_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)

            limiter = UsageLimiter.from_rules(free_plan.rules_json)

            for _ in range(20):
                limiter.consume(session, user_id=user.id, usage_type="product_collect", amount=1)

            with self.assertRaises(PermissionError):
                limiter.consume(session, user_id=user.id, usage_type="product_collect", amount=1)

            used = session.scalar(select(func.count()).select_from(UsageRecord).where(UsageRecord.user_id == user.id))
            self.assertEqual(20, used)

    def test_usage_limiter_allows_basic_more_than_free(self) -> None:
        with Session(self.engine) as session:
            self.membership.ensure_default_plans(session)
            basic_plan = session.execute(select(MembershipPlan).where(MembershipPlan.plan_key == "basic")).scalar_one()
            user = User(username="bob", membership_plan_id=basic_plan.id, status="active")
            session.add(user)
            session.commit()
            session.refresh(user)

            limiter = UsageLimiter.from_rules(basic_plan.rules_json)
            limiter.consume(session, user_id=user.id, usage_type="product_collect", amount=21)
            used_today = limiter.get_used_today(session, user_id=user.id, usage_type="product_collect")
            self.assertEqual(21.0, used_today)


if __name__ == "__main__":
    unittest.main()
