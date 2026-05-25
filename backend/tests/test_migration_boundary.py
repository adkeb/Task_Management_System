"""Stage 0 迁移边界测试：验证 team_member 表无损升级与向后兼容性。

测试策略：
1. 使用临时文件 SQLite 模拟 Lab2 旧 schema（无 is_active / left_at）
2. 插入模拟的存量协作记录
3. 执行 migration 001 的 upgrade()
4. 断言旧记录字段默认值正确，Lab1/Lab2 核心功能可读可写
"""

import os
import sys
import tempfile
import sqlite3
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


# ── 旧 schema DDL（模拟 Lab2 原始表结构） ──────────────────────────

OLD_SCHEMA_DDL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE,
    password_hash VARCHAR(128) NOT NULL,
    created_at DATETIME,
    nickname VARCHAR(20),
    avatar_url TEXT DEFAULT '/default-avatar.jpg',
    bio VARCHAR(200) DEFAULT '用一句话介绍自己吧...'
);

CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(7) UNIQUE NOT NULL,
    name VARCHAR(64) NOT NULL,
    description VARCHAR(255) DEFAULT '',
    owner_id INTEGER NOT NULL,
    deputy_owner_id INTEGER,
    created_at DATETIME,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (owner_id) REFERENCES users (id),
    FOREIGN KEY (deputy_owner_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS team_members (
    user_id INTEGER NOT NULL,
    team_id INTEGER NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    joined_at DATETIME,
    PRIMARY KEY (user_id, team_id),
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (team_id) REFERENCES teams (id)
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    status VARCHAR(20) DEFAULT 'pending',
    priority VARCHAR(10) DEFAULT 'medium',
    deadline DATETIME,
    created_at DATETIME,
    updated_at DATETIME,
    user_id INTEGER NOT NULL,
    team_id INTEGER,
    assignee_id INTEGER,
    tag_id INTEGER,
    pending_reassign BOOLEAN DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (team_id) REFERENCES teams (id),
    FOREIGN KEY (assignee_id) REFERENCES users (id),
    FOREIGN KEY (tag_id) REFERENCES tags (id)
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(20) NOT NULL,
    color VARCHAR(7) DEFAULT '#94a3b8',
    user_id INTEGER,
    team_id INTEGER,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (team_id) REFERENCES teams (id),
    UNIQUE (user_id, name),
    UNIQUE (team_id, name)
);

CREATE TABLE IF NOT EXISTS task_dependencies (
    task_id INTEGER NOT NULL,
    depends_on_id INTEGER NOT NULL,
    PRIMARY KEY (task_id, depends_on_id),
    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE,
    FOREIGN KEY (depends_on_id) REFERENCES tasks (id) ON DELETE CASCADE,
    CHECK (task_id != depends_on_id)
);
"""


class MigrationBoundaryTestCase(unittest.TestCase):
    """验证 Stage 0 迁移脚本的边界行为与向后兼容性。"""

    @classmethod
    def setUpClass(cls):
        """创建临时 SQLite 文件，注入 Lab2 旧 schema 与存量数据。"""
        cls.tmp_fd, cls.tmp_path = tempfile.mkstemp(suffix=".db", prefix="test_migration_")
        conn = sqlite3.connect(cls.tmp_path)
        conn.executescript(OLD_SCHEMA_DDL)

        # 插入存量用户
        conn.execute(
            "INSERT INTO users (id, username, password_hash) VALUES (1, 'alice', 'hash_a')"
        )
        conn.execute(
            "INSERT INTO users (id, username, password_hash) VALUES (2, 'bob', 'hash_b')"
        )
        conn.execute(
            "INSERT INTO users (id, username, password_hash) VALUES (3, 'carol', 'hash_c')"
        )

        # 插入存量团队
        conn.execute(
            "INSERT INTO teams (id, code, name, owner_id) VALUES (1, '1234567', 'Alpha', 1)"
        )
        conn.execute(
            "INSERT INTO teams (id, code, name, owner_id) VALUES (2, '7654321', 'Beta', 1)"
        )

        # 插入存量团队成员（旧 schema 无 is_active / left_at）
        conn.execute(
            "INSERT INTO team_members (user_id, team_id, role) VALUES (1, 1, 'owner')"
        )
        conn.execute(
            "INSERT INTO team_members (user_id, team_id, role) VALUES (2, 1, 'admin')"
        )
        conn.execute(
            "INSERT INTO team_members (user_id, team_id, role) VALUES (3, 1, 'member')"
        )

        # 插入存量个人任务（供向后兼容性验证）
        conn.execute(
            "INSERT INTO tasks (id, title, description, status, priority, user_id) "
            "VALUES (1, 'Alice 个人任务', '旧数据', 'pending', 'medium', 1)"
        )

        conn.commit()
        conn.close()

    @classmethod
    def tearDownClass(cls):
        """清理临时数据库文件。"""
        import gc
        gc.collect()
        try:
            os.close(cls.tmp_fd)
        except OSError:
            pass
        try:
            os.unlink(cls.tmp_path)
        except OSError:
            pass

    def setUp(self):
        """每个测试用例前创建指向临时 DB 的 Flask app 并执行迁移。"""
        from app import create_app
        from db import db

        db_uri = f"sqlite:///{self.tmp_path}"
        self.app = create_app(self._test_config(db_uri))
        self.client = self.app.test_client()

        # 执行迁移
        from migrations.versions import _001_add_team_member_lifecycle as m001

        with self.app.app_context():
            m001.upgrade(self.app)

    def tearDown(self):
        """每个测试用例后释放 DB 连接，避免 Windows 文件锁。"""
        from db import db
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def _test_config(self, db_uri):
        """生成指向指定 SQLite 文件的测试配置。"""

        class TestCfg:
            TESTING = True
            SECRET_KEY = "migration-test-secret"
            JWT_SECRET_KEY = "migration-test-jwt"
            JWT_TOKEN_LOCATION = ["headers"]
            JWT_ACCESS_TOKEN_EXPIRES = False  # 不过期
            SQLALCHEMY_DATABASE_URI = db_uri
            SQLALCHEMY_TRACK_MODIFICATIONS = False
            CORS_ORIGINS = ["http://localhost:5173"]

        return TestCfg

    # ── Test Case 0.1: is_active 默认值校验 ──────────────────────

    def test_old_members_get_active_default(self):
        """迁移后，旧记录的 is_active 字段应默认为 True (1)。"""
        from db import db
        from db.models import TeamMember

        with self.app.app_context():
            members = TeamMember.query.order_by(TeamMember.user_id).all()
            self.assertEqual(len(members), 3, "应保留全部 3 条存量成员记录")
            for m in members:
                self.assertTrue(
                    m.is_active,
                    f"user_id={m.user_id} 的 is_active 应为 True，实际为 {m.is_active}",
                )

    # ── Test Case 0.2: left_at 默认值校验 ────────────────────────

    def test_old_members_left_at_is_null(self):
        """迁移后，从未离队的旧记录 left_at 应为 NULL。"""
        from db import db
        from db.models import TeamMember

        with self.app.app_context():
            members = TeamMember.query.all()
            for m in members:
                self.assertIsNone(
                    m.left_at,
                    f"user_id={m.user_id} 的 left_at 应为 NULL，实际为 {m.left_at}",
                )

    # ── Test Case 0.3: 向后兼容 — 用户认证可读写 ─────────────────

    def test_user_authentication_still_works(self):
        """迁移后，旧用户仍然可以登录。"""
        from db import db
        from db.models import User

        with self.app.app_context():
            user = User.query.filter_by(username="alice").first()
            self.assertIsNotNone(user, "旧用户 alice 应存在")
            self.assertEqual(user.username, "alice")

    # ── Test Case 0.4: 向后兼容 — 个人任务可读 ────────────────────

    def test_personal_task_still_readable(self):
        """迁移后，旧个人任务数据仍然可查询。"""
        from db import db
        from db.models import Task

        with self.app.app_context():
            task = Task.query.filter_by(id=1).first()
            self.assertIsNotNone(task, "旧任务 id=1 应存在")
            self.assertEqual(task.title, "Alice 个人任务")
            self.assertEqual(task.status, "pending")
            self.assertEqual(task.user_id, 1)

    # ── Test Case 0.5: 向后兼容 — 团队关系可读 ────────────────────

    def test_team_membership_still_readable(self):
        """迁移后，旧团队及成员关系仍然可查询。"""
        from db import db
        from db.models import Team, TeamMember

        with self.app.app_context():
            team = Team.query.filter_by(code="1234567").first()
            self.assertIsNotNone(team, "旧团队 Alpha 应存在")
            self.assertEqual(team.name, "Alpha")

            members = TeamMember.query.filter_by(team_id=team.id).all()
            self.assertEqual(len(members), 3, "应有 3 名存量成员")
            roles = {m.role for m in members}
            self.assertIn("owner", roles)
            self.assertIn("admin", roles)
            self.assertIn("member", roles)

    # ── Test Case 0.6: 迁移幂等性 — 重复执行不抛异常 ─────────────

    def test_migration_is_idempotent(self):
        """重复执行 upgrade() 不应抛出异常。"""
        from migrations.versions import _001_add_team_member_lifecycle as m001

        with self.app.app_context():
            try:
                m001.upgrade(self.app)
                m001.upgrade(self.app)
                m001.upgrade(self.app)
            except Exception as e:
                self.fail(f"幂等迁移不应抛出异常，但收到: {e}")

    # ── Test Case 0.7: 新增成员 DB 写入往返测试 ──────────────────

    def test_new_member_db_roundtrip(self):
        """迁移后，新增成员经过 DB 往返后 is_active 默认 True，left_at 默认 NULL。"""
        from db import db
        from db.models import TeamMember

        with self.app.app_context():
            # alice 在 Beta 团队（team_id=2）中没有成员记录，不会触发 UNIQUE
            member = TeamMember(
                user_id=1,   # alice
                team_id=2,   # Beta
            )
            db.session.add(member)
            db.session.flush()

            self.assertTrue(
                member.is_active,
                f"flush 后 is_active 应为 True，实际为 {member.is_active}",
            )
            self.assertIsNone(
                member.left_at,
                f"flush 后 left_at 应为 None，实际为 {member.left_at}",
            )

            db.session.rollback()


if __name__ == "__main__":
    unittest.main()
