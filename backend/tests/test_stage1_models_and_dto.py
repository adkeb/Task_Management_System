"""Stage 1 数据一致性与 DTO 隔离测试。

验证：
- 数据库级唯一约束锁死重复依赖
- 自环 CHECK 约束拦截
- DependencyService DTO 序列化正确性
- Task 模型职责纯净（无 get_dependency_tree 注入）
"""

import os
import sys
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from db import db, models
from db.models import Task, task_dependencies
from services.dependency_service import DependencyService


class TestConfig:
    TESTING = True
    SECRET_KEY = "stage1-test-secret"
    JWT_SECRET_KEY = "stage1-test-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class Stage1UniquenessTestCase(unittest.TestCase):
    """测试 task_dependencies 表的物理约束。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        # 插入两个用户和两个任务
        from db.models import User
        u1 = User(username="u1", password_hash="h")
        u2 = User(username="u2", password_hash="h")
        db.session.add_all([u1, u2])
        db.session.flush()
        t1 = Task(title="Task A", user_id=u1.id)
        t2 = Task(title="Task B", user_id=u1.id)
        db.session.add_all([t1, t2])
        db.session.commit()
        cls.task_a_id = t1.id
        cls.task_b_id = t2.id

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    # ── 1.1 唯一性锁死 ──────────────────────────────────────

    def test_duplicate_dependency_is_rejected(self):
        """连续两次写入相同依赖记录应抛出 IntegrityError。"""
        tid = self.task_a_id
        did = self.task_b_id

        # 第一次写入
        ins = task_dependencies.insert().values(task_id=tid, depends_on_id=did)
        db.session.execute(ins)
        db.session.commit()

        # 第二次写入 — 应触发 UNIQUE 约束
        with self.assertRaises(Exception) as ctx:
            ins2 = task_dependencies.insert().values(task_id=tid, depends_on_id=did)
            db.session.execute(ins2)
            db.session.commit()

        db.session.rollback()
        self.assertIn("UNIQUE", str(ctx.exception).upper(),
                      "重复依赖应被唯一约束拦截")

    # ── 1.2 自环锁死 ────────────────────────────────────────

    def test_self_loop_is_rejected(self):
        """插入 task_id == depends_on_id 的记录应被 CHECK 约束拦截。"""
        tid = self.task_a_id

        with self.assertRaises(Exception) as ctx:
            ins = task_dependencies.insert().values(task_id=tid, depends_on_id=tid)
            db.session.execute(ins)
            db.session.commit()

        db.session.rollback()
        self.assertIn("no_self_dependency", str(ctx.exception),
                      "自环应被 CHECK 约束拦截")


class Stage1DTOIsolationTestCase(unittest.TestCase):
    """测试 DependencyService DTO 序列化与 Model 职责隔离。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        from db.models import User
        u = User(username="dto_user", password_hash="h")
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

    # ── 2.1 DTO 序列化正确性 ────────────────────────────────

    def test_serialize_dependency_tree_output_structure(self):
        """序列化输出应包含正确的前置/后继任务节点。"""
        t_a = Task(title="A", description="前置", user_id=self.user_id)
        t_b = Task(title="B", description="后继", user_id=self.user_id)
        db.session.add_all([t_a, t_b])
        db.session.flush()

        # 建立依赖: B 依赖 A
        db.session.execute(
            task_dependencies.insert().values(task_id=t_b.id, depends_on_id=t_a.id)
        )
        db.session.commit()

        # B 的前置 = [A]; A 的后继 = [B]
        result = DependencyService.serialize_dependency_tree(t_b)
        self.assertIn("predecessors", result)
        self.assertIn("successors", result)
        self.assertEqual(len(result["predecessors"]), 1)
        self.assertEqual(result["predecessors"][0]["title"], "A")
        self.assertEqual(result["predecessors"][0]["status"], "pending")
        self.assertEqual(len(result["successors"]), 0)

        # 从另一侧验证
        result_a = DependencyService.serialize_dependency_tree(t_a)
        self.assertEqual(len(result_a["predecessors"]), 0)
        self.assertEqual(len(result_a["successors"]), 1)
        self.assertEqual(result_a["successors"][0]["title"], "B")

    # ── 2.2 DTO 节点字段完整性 ──────────────────────────────

    def test_dto_node_contains_required_fields(self):
        """每个图节点应包含 id, title, status, deadline。"""
        t = Task(title="Solo", user_id=self.user_id, status="in_progress")
        db.session.add(t)
        db.session.commit()

        result = DependencyService.serialize_dependency_tree(t)
        for node in result["predecessors"] + result["successors"]:
            for key in ("id", "title", "status", "deadline"):
                self.assertIn(key, node, f"节点缺少字段 {key}")

    # ── 2.3 Model 职责纯洁性 ────────────────────────────────

    def test_task_model_has_no_get_dependency_tree(self):
        """Task 模型上不应存在 get_dependency_tree 方法。"""
        self.assertFalse(
            hasattr(Task, "get_dependency_tree"),
            "Task 模型不应包含 get_dependency_tree() DTO 方法",
        )


if __name__ == "__main__":
    unittest.main()
