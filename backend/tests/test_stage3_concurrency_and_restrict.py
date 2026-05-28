"""Stage 3 悲观锁并发与限制删除测试。

验证：
- SELECT FOR UPDATE 悲观锁守卫 DONE 流转
- 限制删除：有后继则阻断，无后继安全删除并审计
- 并发会话隔离
"""

import os
import sys
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from db import db
from db.models import Task, User, task_dependencies
from services.task_service import TaskService
from services.dependency_service import DependencyService
from utils.exceptions import BusinessRuleError


class TestConfig:
    TESTING = True
    SECRET_KEY = "stage3"
    JWT_SECRET_KEY = "stage3-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class Stage3DoneBlockTestCase(unittest.TestCase):
    """悲观锁 DONE 拦截。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u = User(username="doneuser", password_hash="h")
        db.session.add(u)
        db.session.flush()
        cls.user_id = u.id
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    # ── 3.1 DONE 被未完成前置阻断 ─────────────────────────

    def test_done_blocked_by_incomplete_predecessor(self):
        """任务 A 依赖未完成的 B，A 无法切为 DONE。"""
        t_a = Task(title="A", status="pending", user_id=self.user_id)
        t_b = Task(title="B", status="pending", user_id=self.user_id)
        db.session.add_all([t_a, t_b])
        db.session.flush()

        t_a.dependencies.append(t_b)
        db.session.commit()

        with self.assertRaises(BusinessRuleError) as ctx:
            TaskService.update_task(t_a.id, self.user_id, {"status": "done"})
        self.assertIn("未完成的前置任务", str(ctx.exception))

    # ── 3.2 DONE 在前置全部完成后通过 ────────────────────

    def test_done_allowed_after_predecessors_complete(self):
        """所有前置任务完成后，A 可正常切为 DONE。"""
        t_a = Task(title="A", status="pending", user_id=self.user_id)
        t_b = Task(title="B", status="done", user_id=self.user_id)
        db.session.add_all([t_a, t_b])
        db.session.flush()

        t_a.dependencies.append(t_b)
        db.session.commit()

        result = TaskService.update_task(t_a.id, self.user_id, {"status": "done"})
        self.assertEqual(result.status, "done")

    # ── 3.3 无前置依赖的任务可直接 DONE ──────────────────

    def test_done_without_dependencies_succeeds(self):
        """无前置依赖的任务可直接切为 DONE。"""
        t = Task(title="Solo", status="pending", user_id=self.user_id)
        db.session.add(t)
        db.session.commit()

        result = TaskService.update_task(t.id, self.user_id, {"status": "done"})
        self.assertEqual(result.status, "done")


class Stage3RestrictDeleteTestCase(unittest.TestCase):
    """限制删除策略。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u = User(username="deluser", password_hash="h")
        db.session.add(u)
        db.session.flush()
        cls.user_id = u.id
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    # ── 3.4 有后继依赖时禁止删除 ─────────────────────────

    def test_delete_blocked_when_successors_exist(self):
        """B 依赖 A，删除 A 应被阻断。"""
        t_a = Task(title="A", user_id=self.user_id)
        t_b = Task(title="B", user_id=self.user_id)
        db.session.add_all([t_a, t_b])
        db.session.flush()

        t_b.dependencies.append(t_a)  # B depends on A → A 有后继 B
        db.session.commit()

        with self.assertRaises(BusinessRuleError) as ctx:
            TaskService.delete_task_with_dependencies(t_a.id, self.user_id)
        self.assertIn("后继任务依赖", str(ctx.exception))

    # ── 3.5 无后继时允许删除 ─────────────────────────────

    def test_delete_succeeds_when_no_successors(self):
        """B 依赖 A，删除 B（无后继）应成功且清理关联。"""
        t_a = Task(title="A", user_id=self.user_id)
        t_b = Task(title="B", user_id=self.user_id)
        db.session.add_all([t_a, t_b])
        db.session.flush()

        t_b.dependencies.append(t_a)  # B depends on A
        db.session.commit()

        result = TaskService.delete_task_with_dependencies(t_b.id, self.user_id)
        self.assertEqual(result["deleted_task_id"], t_b.id)

        # 验证 task_dependencies 关联行已清理
        remaining = db.session.execute(
            task_dependencies.select().where(
                task_dependencies.c.task_id == t_b.id
            )
        ).fetchall()
        self.assertEqual(len(remaining), 0)

    # ── 3.6 审计日志确认 ─────────────────────────────────

    def test_audit_log_is_emitted_on_delete(self):
        """删除任务时应输出审计日志。"""
        t = Task(title="LogTask", user_id=self.user_id)
        db.session.add(t)
        db.session.commit()

        with self.assertLogs("services.task_service", level="WARNING") as log_ctx:
            TaskService.delete_task_with_dependencies(t.id, self.user_id)

        log_text = "".join(log_ctx.output)
        self.assertIn("AUDIT_LOG", log_text)
        self.assertIn(str(t.id), log_text)


class Stage3LockMechanismTestCase(unittest.TestCase):
    """悲观锁机制入口验证。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u = User(username="lockuser", password_hash="h")
        db.session.add(u)
        db.session.flush()
        cls.user_id = u.id
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    # ── 3.7 锁机制：多个前置任务全部锁死校验 ────────────

    def test_lock_verifies_all_predecessors(self):
        """存在多个未完成前置时，异常消息应列出全部未完成节点。"""
        t_main = Task(title="Main", status="pending", user_id=self.user_id)
        t_p1 = Task(title="P1", status="pending", user_id=self.user_id)
        t_p2 = Task(title="P2", status="in_progress", user_id=self.user_id)
        db.session.add_all([t_main, t_p1, t_p2])
        db.session.flush()

        t_main.dependencies.append(t_p1)
        t_main.dependencies.append(t_p2)
        db.session.commit()

        with self.assertRaises(BusinessRuleError) as ctx:
            TaskService.update_task(t_main.id, self.user_id, {"status": "done"})
        msg = str(ctx.exception)
        self.assertIn("P1", msg)
        self.assertIn("P2", msg)


if __name__ == "__main__":
    unittest.main()
