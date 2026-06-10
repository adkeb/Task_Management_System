import os
import sqlite3
import sys
import tempfile
import unittest
from types import SimpleNamespace

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


OLD_SCHEMA_WITHOUT_LAB4_TABLES = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE,
    password_hash VARCHAR(128) NOT NULL,
    created_at DATETIME,
    nickname VARCHAR(20),
    avatar_url TEXT DEFAULT '/default-avatar.jpg',
    bio VARCHAR(200) DEFAULT '用一句话介绍自己吧...'
);

CREATE TABLE teams (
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

CREATE TABLE team_members (
    user_id INTEGER NOT NULL,
    team_id INTEGER NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    joined_at DATETIME,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    left_at DATETIME,
    PRIMARY KEY (user_id, team_id),
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (team_id) REFERENCES teams (id)
);

CREATE TABLE tasks (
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

CREATE TABLE tags (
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
"""


class Lab4ActivityLogMigrationTestCase(unittest.TestCase):
    """验证 Lab4 兼容迁移能让旧库支持操作日志。"""

    def setUp(self):
        self.tmp_fd, self.tmp_path = tempfile.mkstemp(suffix=".db", prefix="test_lab4_migration_")
        conn = sqlite3.connect(self.tmp_path)
        conn.executescript(OLD_SCHEMA_WITHOUT_LAB4_TABLES)
        conn.execute(
            "INSERT INTO users (id, username, password_hash) VALUES (1, 'alice', 'hash_a')"
        )
        conn.execute(
            "INSERT INTO tasks (id, title, description, status, priority, user_id) "
            "VALUES (1, '旧库任务', '旧数据', 'pending', 'medium', 1)"
        )
        conn.commit()
        conn.close()

        from app import create_app

        self.app = create_app(self._test_config(f"sqlite:///{self.tmp_path}"))

    def tearDown(self):
        from db import db

        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

        try:
            os.close(self.tmp_fd)
        except OSError:
            pass
        try:
            os.unlink(self.tmp_path)
        except OSError:
            pass

    def _test_config(self, db_uri):
        class TestCfg:
            TESTING = True
            SECRET_KEY = "lab4-migration-test-secret"
            JWT_SECRET_KEY = "lab4-migration-test-jwt"
            JWT_TOKEN_LOCATION = ["headers"]
            JWT_ACCESS_TOKEN_EXPIRES = False
            SQLALCHEMY_DATABASE_URI = db_uri
            SQLALCHEMY_TRACK_MODIFICATIONS = False
            CORS_ORIGINS = ["http://localhost:5173"]

        return TestCfg

    def _table_names(self):
        conn = sqlite3.connect(self.tmp_path)
        try:
            return {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
        finally:
            conn.close()

    def test_upgrade_creates_required_tables_without_dropping_old_data(self):
        from migrations.versions import _005_add_activity_log_and_dependency_tables as m005

        with self.app.app_context():
            m005.upgrade(self.app)

        tables = self._table_names()
        self.assertIn("activity_log", tables)
        self.assertIn("task_dependencies", tables)

        conn = sqlite3.connect(self.tmp_path)
        try:
            old_task = conn.execute("SELECT title FROM tasks WHERE id = 1").fetchone()
            self.assertEqual(("旧库任务",), old_task)
        finally:
            conn.close()

    def test_upgrade_is_idempotent_and_task_log_service_can_write(self):
        from db.models import ActivityLog
        from migrations.versions import _005_add_activity_log_and_dependency_tables as m005
        from services.task_log_service import TaskLogService

        with self.app.app_context():
            m005.upgrade(self.app)
            m005.upgrade(self.app)

            TaskLogService.log_create(
                SimpleNamespace(id=1, title="旧库任务", team_id=None),
                actor_id=1,
            )

            log_entry = ActivityLog.query.filter_by(target_id=1).one()
            self.assertEqual("alice", log_entry.actor_name)
            self.assertEqual("CREATE", log_entry.log_type)
            self.assertIn("旧库任务", log_entry.content)


if __name__ == "__main__":
    unittest.main()
