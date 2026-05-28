"""Owner转让并离开 + 副Owner功能测试。

验证：
- Owner转让并离开接口 (leave-with-transfer)
- 自动选择继任者（副Owner > Admin > Member）
- 指定继任者离开
- 副Owner设置/移除
- 副Owner作为自动继任者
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


class OwnerLeaveWithTransferTestCase(unittest.TestCase):
    """Owner转让并离开测试。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        alice = User(username="alice", password_hash="h")
        bob = User(username="bob", password_hash="h")
        charlie = User(username="charlie", password_hash="h")
        dave = User(username="dave", password_hash="h")
        db.session.add_all([alice, bob, charlie, dave])
        db.session.flush()
        cls.alice_id = alice.id
        cls.bob_id = bob.id
        cls.charlie_id = charlie.id
        cls.dave_id = dave.id

        team = Team(code="LTRN01", name="LeaveTransferTeam", owner_id=cls.alice_id)
        db.session.add(team)
        db.session.flush()
        cls.team_id = team.id
        cls.team_code = team.code

        db.session.add(TeamMember(team_id=team.id, user_id=cls.alice_id, role=TeamRole.OWNER.value))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.bob_id, role=TeamRole.ADMIN.value))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.charlie_id, role=TeamRole.MEMBER.value))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.dave_id, role=TeamRole.MEMBER.value))
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()
        # 恢复团队状态
        team = db.session.get(Team, self.team_id)
        if team:
            team.is_active = True
            team.owner_id = self.alice_id
            team.deputy_owner_id = None
        # 恢复成员状态
        for uid in [self.alice_id, self.bob_id, self.charlie_id, self.dave_id]:
            tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=uid).first()
            if tm:
                tm.is_active = True
                tm.left_at = None
                tm.role = {
                    self.alice_id: TeamRole.OWNER.value,
                    self.bob_id: TeamRole.ADMIN.value,
                    self.charlie_id: TeamRole.MEMBER.value,
                    self.dave_id: TeamRole.MEMBER.value,
                }[uid]
        # 删除任务
        Task.query.filter_by(team_id=self.team_id).delete()
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── 1. Owner 指定继任者转让并离开 ─────────────────────

    def test_owner_leave_with_specified_successor(self):
        """Owner指定bob为继任者离开，验证bob变为Owner。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                json={"successor_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertEqual(data["successor_id"], self.bob_id)

            # 验证数据库状态
            alice_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.alice_id).first()
            bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
            team = db.session.get(Team, self.team_id)

            self.assertFalse(alice_tm.is_active)
            self.assertIsNotNone(alice_tm.left_at)
            self.assertEqual(bob_tm.role, TeamRole.OWNER.value)
            self.assertEqual(team.owner_id, self.bob_id)

    # ── 2. Owner 自动选择继任者（Admin优先） ────────────────

    def test_owner_leave_auto_select_admin(self):
        """无副Owner时，自动选择Admin作为继任者。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                json={},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()

            # 应选择bob (Admin) 作为继任者
            self.assertEqual(data["successor_id"], self.bob_id)

            bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
            self.assertEqual(bob_tm.role, TeamRole.OWNER.value)

    # ── 3. Owner 自动选择继任者（副Owner优先） ──────────────

    def test_owner_leave_auto_select_deputy(self):
        """有副Owner时，优先选择副Owner作为继任者。"""
        with self.app.app_context():
            # 设置charlie为副Owner
            team = db.session.get(Team, self.team_id)
            team.deputy_owner_id = self.charlie_id
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                json={},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()

            # 应选择charlie (副Owner) 作为继任者
            self.assertEqual(data["successor_id"], self.charlie_id)

            charlie_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.charlie_id).first()
            self.assertEqual(charlie_tm.role, TeamRole.OWNER.value)

    # ── 4. Owner 离开后未完成任务处理 ─────────────────────

    def test_owner_leave_handles_unfinished_tasks(self):
        """Owner离开后，其未完成任务应被处理。"""
        with self.app.app_context():
            # 给Owner分配一个未完成任务
            task = Task(
                title="OwnerTask", status="pending", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.alice_id
            )
            db.session.add(task)
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                json={"successor_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            # 验证任务被处理
            task_after = db.session.get(Task, task.id)
            self.assertIsNone(task_after.assignee_id)

    # ── 5. Member 不能使用 leave-with-transfer ──────────────

    def test_member_cannot_use_leave_with_transfer(self):
        """Member尝试使用leave-with-transfer，应返回403。"""
        with self.app.app_context():
            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)


class DeputyOwnerTestCase(unittest.TestCase):
    """副Owner功能测试。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        alice = User(username="alice", password_hash="h")
        bob = User(username="bob", password_hash="h")
        charlie = User(username="charlie", password_hash="h")
        db.session.add_all([alice, bob, charlie])
        db.session.flush()
        cls.alice_id = alice.id
        cls.bob_id = bob.id
        cls.charlie_id = charlie.id

        team = Team(code="DEP01", name="DeputyTeam", owner_id=cls.alice_id)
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
        # 恢复团队状态
        team = db.session.get(Team, self.team_id)
        if team:
            team.deputy_owner_id = None
            team.owner_id = self.alice_id
        # 恢复成员状态和角色
        role_map = {
            self.alice_id: TeamRole.OWNER.value,
            self.bob_id: TeamRole.ADMIN.value,
            self.charlie_id: TeamRole.MEMBER.value,
        }
        for uid in [self.alice_id, self.bob_id, self.charlie_id]:
            tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=uid).first()
            if tm:
                tm.is_active = True
                tm.left_at = None
                tm.role = role_map[uid]
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── 6. 设置副Owner ─────────────────────────────────────

    def test_set_deputy_owner(self):
        """Owner设置bob为副Owner，验证成功。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/deputy-owner",
                json={"deputy_owner_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            # 验证数据库
            team = db.session.get(Team, self.team_id)
            self.assertEqual(team.deputy_owner_id, self.bob_id)

    # ── 7. 获取副Owner ─────────────────────────────────────

    def test_get_deputy_owner(self):
        """设置副Owner后，GET接口返回正确信息。"""
        with self.app.app_context():
            # 先设置副Owner
            team = db.session.get(Team, self.team_id)
            team.deputy_owner_id = self.bob_id
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().get(
                f"/api/teams/{self.team_code}/deputy-owner",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertIsNotNone(data.get("deputy_owner"))
            self.assertEqual(data["deputy_owner"]["id"], self.bob_id)

    # ── 8. 移除副Owner ─────────────────────────────────────

    def test_remove_deputy_owner(self):
        """Owner移除副Owner，验证成功。"""
        with self.app.app_context():
            # 先设置副Owner
            team = db.session.get(Team, self.team_id)
            team.deputy_owner_id = self.bob_id
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/deputy-owner",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)

            # 验证数据库
            team_after = db.session.get(Team, self.team_id)
            self.assertIsNone(team_after.deputy_owner_id)

    # ── 9. 不能将自己设为副Owner ────────────────────────────

    def test_cannot_set_self_as_deputy(self):
        """Owner不能将自己设为副Owner。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/deputy-owner",
                json={"deputy_owner_id": self.alice_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 400)

    # ── 10. Member不能设置副Owner ───────────────────────────

    def test_member_cannot_set_deputy(self):
        """Member尝试设置副Owner，应返回403。"""
        with self.app.app_context():
            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/deputy-owner",
                json={"deputy_owner_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

    # ── 11. 副Owner离队后自动继任失效 ──────────────────────

    def test_deputy_left_team_no_longer_successor(self):
        """副Owner离队后，自动继任应选择其他人。"""
        with self.app.app_context():
            # 设置charlie为副Owner
            team = db.session.get(Team, self.team_id)
            team.deputy_owner_id = self.charlie_id
            db.session.commit()

            # charlie离队
            charlie_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.charlie_id).first()
            charlie_tm.is_active = False
            charlie_tm.left_at = db.func.now()
            db.session.commit()

            # Owner离开，应自动选择bob (Admin)
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave-with-transfer",
                json={},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()

            # 应选择bob (Admin) 而不是charlie (已离队的副Owner)
            self.assertEqual(data["successor_id"], self.bob_id)


if __name__ == "__main__":
    unittest.main()
