"""A13-A15: 团队依赖权限测试。

验证：
- Owner可以添加和删除依赖
- Admin可以添加和删除依赖
- Member不能添加依赖（返回403）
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


class TeamDependencyPermissionsTestCase(unittest.TestCase):
    """团队依赖权限测试。"""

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

        team = Team(code="DEPS01", name="DepTeam", owner_id=cls.alice_id)
        db.session.add(team)
        db.session.flush()
        cls.team_id = team.id
        cls.team_code = team.code

        db.session.add(TeamMember(team_id=team.id, user_id=cls.alice_id, role=TeamRole.OWNER))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.bob_id, role=TeamRole.ADMIN))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.charlie_id, role=TeamRole.MEMBER))
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()
        # 清除该团队的所有任务（连同依赖关系一并清理）
        Task.query.filter_by(team_id=self.team_id).delete()
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── A13: Owner可以添加和删除依赖 ─────────────────────────

    def test_owner_can_add_and_remove_dependency(self):
        """alice作为Owner添加和删除依赖，验证成功。"""
        with self.app.app_context():
            task_a = Task(title="TaskA", status="pending", user_id=self.alice_id, team_id=self.team_id)
            task_b = Task(title="TaskB", status="pending", user_id=self.alice_id, team_id=self.team_id)
            db.session.add_all([task_a, task_b])
            db.session.flush()
            a_id, b_id = task_a.id, task_b.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # 添加依赖 A -> B
            resp_add = self.app.test_client().post(
                f"/api/teams/{self.team_code}/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertIn(resp_add.status_code, [200, 201])

            # 删除依赖
            resp_del = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp_del.status_code, 200)

    # ── A14: Admin可以添加和删除依赖 ─────────────────────────

    def test_admin_can_add_and_remove_dependency(self):
        """bob作为Admin添加和删除依赖，验证成功。"""
        with self.app.app_context():
            task_a = Task(title="TaskA", status="pending", user_id=self.alice_id, team_id=self.team_id)
            task_b = Task(title="TaskB", status="pending", user_id=self.alice_id, team_id=self.team_id)
            db.session.add_all([task_a, task_b])
            db.session.flush()
            a_id, b_id = task_a.id, task_b.id
            db.session.commit()

            headers = self._token_headers(self.bob_id)

            # 添加依赖 A -> B
            resp_add = self.app.test_client().post(
                f"/api/teams/{self.team_code}/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertIn(resp_add.status_code, [200, 201])

            # 删除依赖
            resp_del = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp_del.status_code, 200)

    # ── A15: Member不能添加依赖 ──────────────────────────────

    def test_member_cannot_add_dependency(self):
        """charlie作为Member添加依赖，验证返回403。"""
        with self.app.app_context():
            task_a = Task(title="TaskA", status="pending", user_id=self.alice_id, team_id=self.team_id)
            task_b = Task(title="TaskB", status="pending", user_id=self.alice_id, team_id=self.team_id)
            db.session.add_all([task_a, task_b])
            db.session.flush()
            a_id, b_id = task_a.id, task_b.id
            db.session.commit()

            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
