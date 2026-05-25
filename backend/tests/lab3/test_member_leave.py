"""A10-A12: 成员离队测试。

验证：
- 成员离队后未完成任务assignee置空
- 成员离队后已完成任务assignee保留
- 离队后访问团队空间返回403
"""

import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import unittest
from flask_jwt_extended import create_access_token
from app import create_app
from db import db
from db.models import User, Team, TeamMember, Task, TeamRole


class TestConfig:
    TESTING = True
    SECRET_KEY = "lab3-test-secret"
    JWT_SECRET_KEY = "lab3-test-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class MemberLeaveTestCase(unittest.TestCase):
    """成员离队测试。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        alice = User(username="alice", password_hash="h")
        bob = User(username="bob", password_hash="h")
        db.session.add_all([alice, bob])
        db.session.flush()
        cls.alice_id = alice.id
        cls.bob_id = bob.id

        team = Team(code="LEAVE01", name="LeaveTeam", owner_id=cls.alice_id)
        db.session.add(team)
        db.session.flush()
        cls.team_id = team.id
        cls.team_code = team.code

        db.session.add(TeamMember(team_id=team.id, user_id=cls.alice_id, role=TeamRole.OWNER))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.bob_id, role=TeamRole.MEMBER))
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()
        # 恢复bob的活跃状态
        bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
        if bob_tm:
            bob_tm.is_active = True
            bob_tm.left_at = None
        # 删除该团队下bob的所有任务
        Task.query.filter_by(team_id=self.team_id, assignee_id=self.bob_id).delete()
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── A10: 离队后未完成任务assignee置空 ─────────────────────

    def test_member_leave_unfinished_tasks_unassigned(self):
        """bob离队后，验证pending任务的assignee_id为None。"""
        with self.app.app_context():
            pending_task = Task(
                title="PendingTask", status="pending", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.bob_id
            )
            db.session.add(pending_task)
            db.session.commit()

            headers = self._token_headers(self.bob_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            task = db.session.get(Task, pending_task.id)
            self.assertIsNone(task.assignee_id)

    # ── A11: 离队后done任务assignee保留 ───────────────────────

    def test_member_leave_done_tasks_unchanged(self):
        """bob离队后，验证done任务的assignee_id仍为bob_id。"""
        with self.app.app_context():
            done_task = Task(
                title="DoneTask", status="done", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.bob_id
            )
            db.session.add(done_task)
            db.session.commit()

            headers = self._token_headers(self.bob_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            task = db.session.get(Task, done_task.id)
            self.assertEqual(task.assignee_id, self.bob_id)

    # ── A12: 离队后访问团队空间返回403 ─────────────────────────

    def test_member_after_leave_gets_403(self):
        """bob离队后访问团队空间，验证返回403。"""
        with self.app.app_context():
            headers = self._token_headers(self.bob_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            resp_after = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks",
                headers=headers
            )
            self.assertEqual(resp_after.status_code, 403)


if __name__ == "__main__":
    unittest.main()
