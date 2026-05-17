import os
import tempfile
import unittest

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base
from app.db.session import create_sqlite_engine
from app.models.database import MembershipPlan, User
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


if __name__ == "__main__":
    unittest.main()

