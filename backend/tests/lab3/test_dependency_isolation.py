"""A16-A22: 依赖隔离与DAG测试。

验证：
- 个人任务不能依赖团队任务（ValueError）
- 团队任务不能依赖其他团队任务（ValueError）
- 个人任务不能依赖他人的个人任务（ValueError）
- 自环被拒绝（400）
- 多前置依赖成功
- 多后继依赖成功
- DONE被前置任务阻塞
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
from db.models import User, Team, TeamMember, Task, TeamRole, task_dependencies
from services.task_service import TaskService
from services.dependency_service import DependencyService


class TestConfig:
    TESTING = True
    SECRET_KEY = "lab3-test-secret"
    JWT_SECRET_KEY = "lab3-test-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class DependencyIsolationTestCase(unittest.TestCase):
    """依赖隔离与DAG测试。"""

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

        # 团队1: owner=alice, member=bob
        team1 = Team(code="ISO01", name="IsoTeam1", owner_id=cls.alice_id)
        db.session.add(team1)
        db.session.flush()
        cls.team1_id = team1.id
        cls.team1_code = team1.code
        db.session.add(TeamMember(team_id=team1.id, user_id=cls.alice_id, role=TeamRole.OWNER))
        db.session.add(TeamMember(team_id=team1.id, user_id=cls.bob_id, role=TeamRole.MEMBER))

        # 团队2: owner=bob
        team2 = Team(code="ISO02", name="IsoTeam2", owner_id=cls.bob_id)
        db.session.add(team2)
        db.session.flush()
        cls.team2_id = team2.id
        cls.team2_code = team2.code
        db.session.add(TeamMember(team_id=team2.id, user_id=cls.bob_id, role=TeamRole.OWNER))
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()
        db.session.expunge_all()
        # 清除依赖关系（SQLite默认不启用外键级联，需手动清理）
        db.session.execute(task_dependencies.delete())
        db.session.commit()
        # 清除alice和bob的所有任务
        Task.query.filter(
            (Task.user_id == self.alice_id) | (Task.user_id == self.bob_id)
        ).delete()
        db.session.commit()

    def _token_headers(self, user_id):
        token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    # ── A16: 个人任务不能依赖团队任务 ─────────────────────────

    def test_personal_cannot_depend_on_team_task(self):
        """通过Service层add_dependency，个人任务依赖团队任务，验证抛ValueError。"""
        with self.app.app_context():
            personal = Task(title="Personal", status="pending", user_id=self.alice_id, team_id=None)
            team_task = Task(title="TeamTask", status="pending", user_id=self.alice_id, team_id=self.team1_id)
            db.session.add_all([personal, team_task])
            db.session.flush()
            db.session.commit()

            with self.assertRaises(ValueError) as ctx:
                TaskService.add_task_dependency(personal.id, team_task.id, self.alice_id)
            self.assertIn("个人任务不能依赖团队任务", str(ctx.exception))

    # ── A17: 团队任务不能依赖其他团队任务 ─────────────────────

    def test_team_task_cannot_depend_on_other_team(self):
        """团队1任务依赖团队2任务，验证作用域拦截。"""
        with self.app.app_context():
            team1_task = Task(title="Team1Task", status="pending", user_id=self.alice_id, team_id=self.team1_id)
            team2_task = Task(title="Team2Task", status="pending", user_id=self.bob_id, team_id=self.team2_id)
            db.session.add_all([team1_task, team2_task])
            db.session.flush()
            db.session.commit()

            with self.assertRaises((ValueError, Exception)) as ctx:
                # 先直接校验作用域（绕过get_task_by_id权限检查）
                DependencyService.validate_dependency_scope(team1_task, team2_task)
            self.assertIn("同一团队", str(ctx.exception))

    # ── A18: 个人任务不能依赖他人的个人任务 ───────────────────

    def test_personal_cannot_depend_on_others_task(self):
        """alice的个人任务依赖bob的个人任务，验证作用域拦截。"""
        with self.app.app_context():
            alice_task = Task(title="AliceTask", status="pending", user_id=self.alice_id, team_id=None)
            bob_task = Task(title="BobTask", status="pending", user_id=self.bob_id, team_id=None)
            db.session.add_all([alice_task, bob_task])
            db.session.flush()
            db.session.commit()

            with self.assertRaises((ValueError, Exception)) as ctx:
                # 先直接校验作用域（绕过get_task_by_id权限检查）
                DependencyService.validate_dependency_scope(alice_task, bob_task)
            self.assertIn("只能依赖自己的", str(ctx.exception))

    # ── A19: 自环被拒绝 ────────────────────────────────────

    def test_self_loop_rejected(self):
        """POST /api/tasks/{id}/dependencies/{id}，验证返回400。"""
        with self.app.app_context():
            task = Task(title="SelfTask", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add(task)
            db.session.flush()
            task_id = task.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)
            resp = self.app.test_client().post(
                f"/api/tasks/{task_id}/dependencies/{task_id}",
                headers=headers
            )
            self.assertEqual(resp.status_code, 400)

    # ── A20: 多前置依赖 ─────────────────────────────────────

    def test_multiple_predecessors(self):
        """A依赖B和C，验证均成功，GET依赖返回2个前置。"""
        with self.app.app_context():
            task_a = Task(title="A", status="pending", user_id=self.alice_id, team_id=None)
            task_b = Task(title="B", status="pending", user_id=self.alice_id, team_id=None)
            task_c = Task(title="C", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add_all([task_a, task_b, task_c])
            db.session.flush()
            a_id, b_id, c_id = task_a.id, task_b.id, task_c.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # A 依赖 B
            resp1 = self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp1.status_code, 200)

            # A 依赖 C
            resp2 = self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{c_id}",
                headers=headers
            )
            self.assertEqual(resp2.status_code, 200)

            # GET 依赖
            resp_get = self.app.test_client().get(
                f"/api/tasks/{a_id}/dependencies",
                headers=headers
            )
            self.assertEqual(resp_get.status_code, 200)
            data = resp_get.get_json()
            preds = data.get("predecessors", [])
            self.assertEqual(len(preds), 2)
            pred_ids = [p["id"] for p in preds]
            self.assertIn(b_id, pred_ids)
            self.assertIn(c_id, pred_ids)

    # ── A21: 多后继依赖 ─────────────────────────────────────

    def test_multiple_successors(self):
        """B被A和C同时依赖，验证成功。"""
        with self.app.app_context():
            task_a = Task(title="A", status="pending", user_id=self.alice_id, team_id=None)
            task_b = Task(title="B", status="pending", user_id=self.alice_id, team_id=None)
            task_c = Task(title="C", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add_all([task_a, task_b, task_c])
            db.session.flush()
            a_id, b_id, c_id = task_a.id, task_b.id, task_c.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # A 依赖 B
            resp1 = self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp1.status_code, 200)

            # C 依赖 B
            resp2 = self.app.test_client().post(
                f"/api/tasks/{c_id}/dependencies/{b_id}",
                headers=headers
            )
            self.assertEqual(resp2.status_code, 200)

            # 验证 B 的后继包含 A 和 C
            succs = DependencyService.get_successors(b_id)
            self.assertEqual(len(succs), 2)
            succ_ids = [s.id for s in succs]
            self.assertIn(a_id, succ_ids)
            self.assertIn(c_id, succ_ids)

    # ── A22: DONE被所有前置任务阻塞 ───────────────────────────

    def test_done_blocked_by_all_predecessors(self):
        """A依赖B和C。完成B不完成C，DONE A失败；完成C后DONE A成功。"""
        with self.app.app_context():
            task_a = Task(title="A", status="pending", user_id=self.alice_id, team_id=None)
            task_b = Task(title="B", status="pending", user_id=self.alice_id, team_id=None)
            task_c = Task(title="C", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add_all([task_a, task_b, task_c])
            db.session.flush()
            a_id, b_id, c_id = task_a.id, task_b.id, task_c.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # 建立依赖 A -> B, A -> C
            self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )
            self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{c_id}",
                headers=headers
            )

            # 完成 B
            self.app.test_client().put(
                f"/api/tasks/{b_id}",
                json={"status": "done"},
                headers=headers
            )

            # 尝试 DONE A，应失败（BusinessRuleError 现在被捕获为 400）
            resp_fail = self.app.test_client().put(
                f"/api/tasks/{a_id}",
                json={"status": "done"},
                headers=headers
            )
            self.assertEqual(resp_fail.status_code, 400, "前置任务未完成时DONE应返回400")

            # 完成 C
            self.app.test_client().put(
                f"/api/tasks/{c_id}",
                json={"status": "done"},
                headers=headers
            )

            # 再次尝试 DONE A，应成功
            resp_success = self.app.test_client().put(
                f"/api/tasks/{a_id}",
                json={"status": "done"},
                headers=headers
            )
            self.assertEqual(resp_success.status_code, 200)


    # ── A23: 反向完成阻塞 — 后继已完成时禁止回退 ────────────────

    def test_done_task_cannot_revert_if_successor_done(self):
        """反向完成阻塞：后继已完成时，前置任务不能回退状态"""
        with self.app.app_context():
            # A 依赖 B，两者都标记为 done
            task_a = Task(title="A", status="pending", user_id=self.alice_id, team_id=None)
            task_b = Task(title="B", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add_all([task_a, task_b])
            db.session.flush()
            a_id, b_id = task_a.id, task_b.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # 建立依赖 A -> B
            self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )

            # 先完成 B（前置），再完成 A（后继）
            self.app.test_client().put(
                f"/api/tasks/{b_id}",
                json={"status": "done"},
                headers=headers
            )
            self.app.test_client().put(
                f"/api/tasks/{a_id}",
                json={"status": "done"},
                headers=headers
            )

            # 尝试将 B 改回 in_progress，应失败（后继 A 已 DONE）
            resp = self.app.test_client().put(
                f"/api/tasks/{b_id}",
                json={"status": "in_progress"},
                headers=headers
            )
            self.assertEqual(resp.status_code, 400, "后继已完成时，前置任务回退应返回400")
            data = resp.get_json()
            self.assertIn("后继任务", data.get("error", ""))

    # ── A24: 反向完成阻塞 — 后继未完成时允许回退 ────────────────

    def test_done_task_can_revert_if_successor_not_done(self):
        """反向完成阻塞：后继未完成时，前置任务可以回退状态"""
        with self.app.app_context():
            # A 依赖 B，B 为 done，A 为 pending
            task_a = Task(title="A", status="pending", user_id=self.alice_id, team_id=None)
            task_b = Task(title="B", status="pending", user_id=self.alice_id, team_id=None)
            db.session.add_all([task_a, task_b])
            db.session.flush()
            a_id, b_id = task_a.id, task_b.id
            db.session.commit()

            headers = self._token_headers(self.alice_id)

            # 建立依赖 A -> B
            self.app.test_client().post(
                f"/api/tasks/{a_id}/dependencies/{b_id}",
                headers=headers
            )

            # 完成 B（前置）
            self.app.test_client().put(
                f"/api/tasks/{b_id}",
                json={"status": "done"},
                headers=headers
            )

            # A 仍为 pending，尝试将 B 改回 in_progress，应成功
            resp = self.app.test_client().put(
                f"/api/tasks/{b_id}",
                json={"status": "in_progress"},
                headers=headers
            )
            self.assertEqual(resp.status_code, 200, "后继未完成时，前置任务回退应成功")


if __name__ == "__main__":
    unittest.main()
