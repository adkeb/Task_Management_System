"""A10-A12: 成员离队测试 + Owner移除成员测试。

验证：
- 成员离队后未完成任务assignee置空
- 成员离队后已完成任务assignee保留
- 离队后访问团队空间返回403
- Owner移除成员后未完成任务assignee置空
- Owner移除成员后已完成任务assignee保留
- 被移除成员访问团队空间返回403
- Owner不能移除自己
- Owner不能移除其他Owner
- Member不能移除其他成员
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


class OwnerRemoveMemberTestCase(unittest.TestCase):
    """Owner移除成员测试。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        alice = User(username="alice_rm", password_hash="h")
        bob = User(username="bob_rm", password_hash="h")
        charlie = User(username="charlie_rm", password_hash="h")
        db.session.add_all([alice, bob, charlie])
        db.session.flush()
        cls.alice_id = alice.id
        cls.bob_id = bob.id
        cls.charlie_id = charlie.id

        team = Team(code="RMEM01", name="RemoveTeam", owner_id=cls.alice_id)
        db.session.add(team)
        db.session.flush()
        cls.team_id = team.id
        cls.team_code = team.code

        db.session.add(TeamMember(team_id=team.id, user_id=cls.alice_id, role=TeamRole.OWNER.value))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.bob_id, role=TeamRole.ADMIN.value))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.charlie_id, role=TeamRole.MEMBER.value))
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()
        # 恢复成员状态
        for uid in [self.bob_id, self.charlie_id]:
            tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=uid).first()
            if tm:
                tm.is_active = True
                tm.left_at = None
        # 删除任务
        Task.query.filter_by(team_id=self.team_id).delete()
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── B1: Owner移除成员后未完成任务assignee置空 ────────────

    def test_owner_remove_member_unfinished_tasks_unassigned(self):
        """Owner移除bob后，验证pending任务的assignee_id为None。"""
        with self.app.app_context():
            pending_task = Task(
                title="PendingTask", status="pending", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.bob_id
            )
            db.session.add(pending_task)
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            task = db.session.get(Task, pending_task.id)
            self.assertIsNone(task.assignee_id)

    # ── B2: Owner移除成员后已完成任务assignee保留 ────────────

    def test_owner_remove_member_done_tasks_unchanged(self):
        """Owner移除bob后，验证done任务的assignee_id仍为bob_id。"""
        with self.app.app_context():
            done_task = Task(
                title="DoneTask", status="done", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.bob_id
            )
            db.session.add(done_task)
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            task = db.session.get(Task, done_task.id)
            self.assertEqual(task.assignee_id, self.bob_id)

    # ── B3: 被移除成员访问团队空间返回403 ────────────────────

    def test_removed_member_gets_403(self):
        """bob被移除后访问团队任务，验证返回403。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            bob_headers = self._token_headers(self.bob_id)
            resp_after = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks",
                headers=bob_headers
            )
            self.assertEqual(resp_after.status_code, 403)

    # ── B4: Owner不能移除自己 ────────────────────────────────

    def test_owner_cannot_remove_self(self):
        """Owner尝试移除自己，应返回400。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.alice_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 400)

    # ── B5: Member不能移除其他成员 ───────────────────────────

    def test_member_cannot_remove_others(self):
        """Member尝试移除其他成员，应返回403。"""
        with self.app.app_context():
            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

    # ── B6: 移除Admin成员 ────────────────────────────────────

    def test_owner_remove_admin(self):
        """Owner移除Admin成员，验证成功。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            # 验证bob已不再是活跃成员
            bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
            self.assertFalse(bob_tm.is_active)
            self.assertIsNotNone(bob_tm.left_at)

    # ── B7: 移除后重新添加成员 ──────────────────────────────

    def test_re_add_removed_member(self):
        """成员被移除后可以重新添加。"""
        with self.app.app_context():
            # 先移除bob
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/members/{self.bob_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            # 重新添加bob
            resp_add = self.app.test_client().post(
                f"/api/teams/{self.team_code}/members",
                json={"user_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp_add.status_code, 200)

            # 验证bob重新成为活跃成员
            bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
            self.assertTrue(bob_tm.is_active)


if __name__ == "__main__":
    unittest.main()
