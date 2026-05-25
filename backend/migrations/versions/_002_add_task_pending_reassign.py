"""Stage 0 补充: 为 tasks 表增加 pending_reassign 字段。

迁移 ID: 002
依赖: 001 (team_member 生命周期字段)
"""

import sqlite3
import os

MIGRATION_ID = "002_add_task_pending_reassign"


def _get_db_path(app):
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if uri.startswith("sqlite:///"):
        db_path = uri[len("sqlite:///"):]
        if not os.path.isabs(db_path):
            db_path = os.path.join(app.instance_path, db_path)
        return db_path
    return None


def upgrade(app):
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "ALTER TABLE tasks ADD COLUMN pending_reassign BOOLEAN DEFAULT 0"
            )
        except sqlite3.OperationalError as e:
            if "duplicate column name" not in str(e).lower():
                raise
        conn.commit()
        print(f"[{MIGRATION_ID}] UPGRADE complete: pending_reassign column added to tasks")
    finally:
        conn.close()


def downgrade(app):
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS _tasks_old (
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
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (team_id) REFERENCES teams (id),
                FOREIGN KEY (assignee_id) REFERENCES users (id),
                FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE SET NULL
            )
        """)
        cursor.execute("""
            INSERT INTO _tasks_old SELECT id, title, description, status, priority,
            deadline, created_at, updated_at, user_id, team_id, assignee_id, tag_id FROM tasks
        """)
        cursor.execute("DROP TABLE tasks")
        cursor.execute("ALTER TABLE _tasks_old RENAME TO tasks")
        conn.commit()
        print(f"[{MIGRATION_ID}] DOWNGRADE complete: pending_reassign column removed from tasks")
    finally:
        conn.close()
