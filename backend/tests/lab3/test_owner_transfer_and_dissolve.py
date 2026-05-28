"""A1-A9: Owner转让与团队解散测试。

验证：
- Owner转让后角色变化
- Owner有done任务时仍可转让
- Owner不能直接离队
- 团队解散软删除
- 解散后访问团队空间/任务/修改任务/添加依赖均被403拦截
- 全景视图排除已解散团队任务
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


class OwnerTransferAndDissolveTestCase(unittest.TestCase):
    """Owner 转让与团队解散测试。"""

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

        team = Team(code="TRANS01", name="TransferTeam", owner_id=cls.alice_id)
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
        # 恢复团队活跃状态
        team = db.session.get(Team, self.team_id)
        if team:
            team.is_active = True
            team.owner_id = self.alice_id
        # 恢复成员状态
        for uid in [self.alice_id, self.bob_id, self.charlie_id]:
            tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=uid).first()
            if tm:
                tm.is_active = True
                tm.left_at = None
        # 恢复角色
        alice_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.alice_id).first()
        if alice_tm:
            alice_tm.role = TeamRole.OWNER.value
        bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
        if bob_tm:
            bob_tm.role = TeamRole.ADMIN.value
        charlie_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.charlie_id).first()
        if charlie_tm:
            charlie_tm.role = TeamRole.MEMBER.value
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── A1: 转让Owner后角色变化 ─────────────────────────────

    def test_transfer_ownership_role_change(self):
        """PUT /api/teams/TRANS01/transfer，验证alice变admin，bob变owner。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/transfer",
                json={"user_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertEqual(data["previous_owner"]["user_id"], self.alice_id)
            self.assertEqual(data["previous_owner"]["new_role"], TeamRole.ADMIN.value)
            self.assertEqual(data["new_owner"]["user_id"], self.bob_id)
            self.assertEqual(data["new_owner"]["new_role"], TeamRole.OWNER.value)

            # 验证数据库状态
            alice_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.alice_id).first()
            bob_tm = TeamMember.query.filter_by(team_id=self.team_id, user_id=self.bob_id).first()
            team = db.session.get(Team, self.team_id)
            self.assertEqual(alice_tm.role, TeamRole.ADMIN.value)
            self.assertEqual(bob_tm.role, TeamRole.OWNER.value)
            self.assertEqual(team.owner_id, self.bob_id)

    # ── A2: Owner有done任务仍可转让 ──────────────────────────

    def test_transfer_with_done_tasks_allowed(self):
        """给owner指派done任务，验证转让仍然成功。"""
        with self.app.app_context():
            task = Task(
                title="DoneTask", status="done", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.alice_id
            )
            db.session.add(task)
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/transfer",
                json={"user_id": self.bob_id},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200,
                             f"转让应成功，实际返回 {resp.status_code}: {resp.get_json()}")

            db.session.delete(task)
            db.session.commit()

    # ── A3: Owner不能直接离队 ───────────────────────────────

    def test_owner_cannot_leave_directly(self):
        """Owner尝试POST /api/teams/TRANS01/leave，验证返回非200。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/leave",
                headers=headers
            )
            self.assertNotEqual(resp.status_code, 200)
            self.assertEqual(resp.status_code, 400)

    # ── A4: 解散团队软删除 ──────────────────────────────────

    def test_dissolve_team_soft_delete(self):
        """DELETE /api/teams/TRANS01/dissolve，验证team.is_active=False。"""
        with self.app.app_context():
            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().delete(
                f"/api/teams/{self.team_code}/dissolve",
                headers=headers
            )
            self.assertEqual(resp.status_code, 200)
            team = db.session.get(Team, self.team_id)
            self.assertFalse(team.is_active)

    # ── A5: 解散后访问团队空间返回403 ─────────────────────────

    def test_dissolved_team_space_returns_403(self):
        """解散后GET /api/teams/TRANS01，验证403。"""
        with self.app.app_context():
            team = db.session.get(Team, self.team_id)
            team.is_active = False
            db.session.commit()

            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().get(
                f"/api/teams/{self.team_code}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

    # ── A6: 解散后获取团队任务返回403 ─────────────────────────

    def test_dissolved_team_tasks_returns_403(self):
        """解散后GET /api/teams/TRANS01/tasks，验证403。"""
        with self.app.app_context():
            team = db.session.get(Team, self.team_id)
            team.is_active = False
            db.session.commit()

            headers = self._token_headers(self.charlie_id)
            resp = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

    # ── A7: 解散后修改团队任务返回403 ─────────────────────────

    def test_dissolved_team_modify_task_returns_403(self):
        """解散后PUT /api/teams/TRANS01/tasks/{id}，验证403。"""
        with self.app.app_context():
            task = Task(
                title="ModifyTask", status="pending", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.charlie_id
            )
            db.session.add(task)
            db.session.flush()
            task_id = task.id
            db.session.commit()

            team = db.session.get(Team, self.team_id)
            team.is_active = False
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().put(
                f"/api/teams/{self.team_code}/tasks/{task_id}",
                json={"title": "Hacked"},
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

            db.session.delete(task)
            db.session.commit()

    # ── A8: 解散后添加依赖返回403 ────────────────────────────

    def test_dissolved_team_add_dependency_returns_403(self):
        """解散后POST依赖接口，验证403。"""
        with self.app.app_context():
            t1 = Task(title="T1", status="pending", user_id=self.alice_id, team_id=self.team_id)
            t2 = Task(title="T2", status="pending", user_id=self.alice_id, team_id=self.team_id)
            db.session.add_all([t1, t2])
            db.session.flush()
            t1_id, t2_id = t1.id, t2.id
            db.session.commit()

            team = db.session.get(Team, self.team_id)
            team.is_active = False
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/teams/{self.team_code}/tasks/{t1_id}/dependencies/{t2_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 403)

            db.session.delete(t1)
            db.session.delete(t2)
            db.session.commit()

    # ── A9: 全景视图排除已解散团队任务 ─────────────────────────

    def test_panorama_excludes_dissolved_team_tasks(self):
        """解散后GET /api/teams/tasks/assigned，验证不含已解散团队任务。"""
        with self.app.app_context():
            task = Task(
                title="TeamTask", status="pending", user_id=self.alice_id,
                team_id=self.team_id, assignee_id=self.alice_id
            )
            db.session.add(task)
            db.session.flush()
            task_id = task.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # 解散前：全景视图应包含该任务
            resp_before = self.app.test_client().get(
                "/api/teams/tasks/assigned",
                headers=headers
            )
            self.assertEqual(resp_before.status_code, 200)
            data_before = resp_before.get_json()
            # 该接口在无分页参数时直接返回任务列表
            items_before = data_before if isinstance(data_before, list) else data_before.get("items", [])
            ids_before = [t["id"] for t in items_before]
            self.assertIn(task_id, ids_before, "解散前应包含团队任务")

            # 解散团队
            team = db.session.get(Team, self.team_id)
            team.is_active = False
            db.session.commit()

            # 解散后：全景视图不应包含该任务
            resp_after = self.app.test_client().get(
                "/api/teams/tasks/assigned",
                headers=headers
            )
            self.assertEqual(resp_after.status_code, 200)
            data_after = resp_after.get_json()
            items_after = data_after if isinstance(data_after, list) else data_after.get("items", [])
            ids_after = [t["id"] for t in items_after]
            self.assertNotIn(task_id, ids_after, "解散后不应包含已解散团队的任务")

            db.session.delete(task)
            db.session.commit()


if __name__ == "__main__":
    unittest.main()
