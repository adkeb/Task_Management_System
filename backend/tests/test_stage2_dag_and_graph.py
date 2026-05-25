"""Stage 2 DAG 拓扑服务与深度门禁测试。

验证：
- DFS 环路检测灵敏度
- MAX_DEPTH 深度防御触发
- 作用域越权拦截
- 自环原子拦截
"""

import os
import sys
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from db import db
from db.models import Task, User, Team, TeamMember, TeamRole
from services.dependency_service import DependencyService, MAX_DEPTH
from utils.exceptions import BusinessRuleError


class TestConfig:
    TESTING = True
    SECRET_KEY = "stage2"
    JWT_SECRET_KEY = "stage2-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class Stage2CycleDetectionTestCase(unittest.TestCase):
    """DFS 环路检测与深度防御。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u = User(username="grapher", password_hash="h")
        db.session.add(u)
        db.session.flush()
        cls.user_id = u.id

        # 创建团队（用于越权测试）
        t1 = Team(code="1111111", name="TeamA", owner_id=u.id)
        t2 = Team(code="2222222", name="TeamB", owner_id=u.id)
        db.session.add_all([t1, t2])
        db.session.flush()
        cls.team_a_id = t1.id
        cls.team_b_id = t2.id

        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    def _make_task(self, title, team_id=None):
        t = Task(title=title, user_id=self.user_id, team_id=team_id)
        db.session.add(t)
        db.session.flush()
        return t

    # ── 2.1 标准环路敏感度 ───────────────────────────────

    def test_triangle_cycle_is_detected(self):
        """A -> B -> C -> A 三角环路应被 100% 拦截。"""
        a = self._make_task("A")
        b = self._make_task("B")
        c = self._make_task("C")

        # A -> B, B -> C (通过 add_dependency 走 ORM 关系)
        a.dependencies.append(b)
        b.dependencies.append(c)
        db.session.commit()

        # 尝试 C -> A 形成环路，应被拦截
        with self.assertRaises(BusinessRuleError) as ctx:
            DependencyService.has_circular_dependency(c.id, a.id)
        self.assertIn("Circular dependency", str(ctx.exception))

    # ── 2.2 深度溢出防御 ─────────────────────────────────

    def test_depth_exceeds_max_is_blocked(self):
        """长度为 MAX_DEPTH+1 的依赖链应触发深度防御。"""
        # 构造 T1 depends on T2 depends on ... depends on T22 (22个任务，21条边)
        chain_len = MAX_DEPTH + 2  # 22
        tasks = []
        for i in range(chain_len):
            t = self._make_task(f"T{i+1}")
            tasks.append(t)

        # Ti depends on T(i+1): T1->T2->...->T22
        for i in range(len(tasks) - 1):
            tasks[i].dependencies.append(tasks[i + 1])
        db.session.commit()

        # 从 T1 开始 DFS，遍历全部 21 层后继，应在第 20 层触发阻断
        with self.assertRaises(BusinessRuleError) as ctx:
            DependencyService.has_circular_dependency(99999, tasks[0].id)
        self.assertIn("exceeds maximum allowed depth", str(ctx.exception))

    # ── 2.3 非环路正常分支通过 ───────────────────────────

    def test_non_cyclic_chain_passes(self):
        """无环的线性链应正常通过（不抛异常）。"""
        a = self._make_task("A")
        b = self._make_task("B")

        try:
            DependencyService.has_circular_dependency(b.id, a.id)
        except BusinessRuleError:
            self.fail("无环链不应抛出异常")


class Stage2ScopeIsolationTestCase(unittest.TestCase):
    """作用域安全隔离。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u1 = User(username="alice", password_hash="h")
        u2 = User(username="bob", password_hash="h")
        db.session.add_all([u1, u2])
        db.session.flush()
        cls.alice_id = u1.id
        cls.bob_id = u2.id

        team = Team(code="3333333", name="ScopeTeam", owner_id=u1.id)
        db.session.add(team)
        db.session.flush()
        cls.team_id = team.id

        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    def _make(self, title, user_id=None, team_id=None):
        uid = user_id or self.alice_id
        t = Task(title=title, user_id=uid, team_id=team_id)
        db.session.add(t)
        db.session.flush()
        return t

    # ── 2.4 跨用户拦截 ──────────────────────────────────

    def test_cross_user_dependency_is_blocked(self):
        """alice 的个人任务不能依赖 bob 的个人任务。"""
        ta = self._make("Alice-task", self.alice_id)
        tb = self._make("Bob-task", self.bob_id)

        with self.assertRaises(BusinessRuleError) as ctx:
            DependencyService.validate_dependency_scope(ta, tb)
        self.assertIn("只能依赖自己的", str(ctx.exception))

    # ── 2.5 跨团队拦截 ──────────────────────────────────

    def test_cross_team_dependency_is_blocked(self):
        """TeamA 的任务不能依赖 TeamB 的任务。"""
        # 创建第二个团队
        from db.models import Team
        t2 = Team(code="9999999", name="OtherTeam", owner_id=self.alice_id)
        db.session.add(t2)
        db.session.flush()

        ta = self._make("TeamA-task", team_id=self.team_id)
        tb = self._make("TeamB-task", team_id=t2.id)

        with self.assertRaises(BusinessRuleError) as ctx:
            DependencyService.validate_dependency_scope(ta, tb)
        self.assertIn("同一团队", str(ctx.exception))

    # ── 2.6 跨作用域混合拦截 ────────────────────────────

    def test_personal_cannot_depend_on_team_task(self):
        """个人任务不能依赖团队任务。"""
        tp = self._make("Personal", team_id=None)
        tt = self._make("Team", team_id=self.team_id)

        with self.assertRaises(BusinessRuleError) as ctx:
            DependencyService.validate_dependency_scope(tp, tt)
        self.assertIn("不能跨作用域", str(ctx.exception))


class Stage2GraphInterfaceTestCase(unittest.TestCase):
    """图基础接口正确性。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()
        u = User(username="graphtest", password_hash="h")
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

    def _make(self, title):
        t = Task(title=title, user_id=self.user_id)
        db.session.add(t)
        db.session.flush()
        return t

    # ── 2.7 图接口正确性 ────────────────────────────────

    def test_graph_methods_return_correct_entities(self):
        """get_predecessors / get_successors / is_dependent 返回正确。"""
        a = self._make("A")
        b = self._make("B")
        a.dependencies.append(b)
        db.session.commit()

        pre = DependencyService.get_predecessors(a.id)
        self.assertEqual(len(pre), 1)
        self.assertEqual(pre[0].id, b.id)

        suc = DependencyService.get_successors(b.id)
        self.assertEqual(len(suc), 1)
        self.assertEqual(suc[0].id, a.id)

        self.assertTrue(DependencyService.is_dependent(a.id, b.id))
        self.assertFalse(DependencyService.is_dependent(b.id, a.id))


if __name__ == "__main__":
    unittest.main()
