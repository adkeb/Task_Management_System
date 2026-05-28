"""Stage 0 补充: 为 teams 表增加 deputy_owner_id 字段。

迁移 ID: 003
依赖: 002 (tasks.pending_reassign)
"""

import sqlite3
import os

MIGRATION_ID = "003_add_team_deputy_owner"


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
                "ALTER TABLE teams ADD COLUMN deputy_owner_id INTEGER REFERENCES users(id)"
            )
        except sqlite3.OperationalError as e:
            if "duplicate column name" not in str(e).lower():
                raise
        conn.commit()
        print(f"[{MIGRATION_ID}] UPGRADE complete: deputy_owner_id column added to teams")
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
            CREATE TABLE IF NOT EXISTS _teams_old (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(7) UNIQUE NOT NULL,
                name VARCHAR(64) NOT NULL,
                description VARCHAR(255) DEFAULT '',
                owner_id INTEGER NOT NULL,
                created_at DATETIME,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (owner_id) REFERENCES users (id)
            )
        """)
        cursor.execute("""
            INSERT INTO _teams_old (id, code, name, description, owner_id, created_at, is_active)
            SELECT id, code, name, description, owner_id, created_at, is_active FROM teams
        """)
        cursor.execute("DROP TABLE teams")
        cursor.execute("ALTER TABLE _teams_old RENAME TO teams")
        conn.commit()
        print(f"[{MIGRATION_ID}] DOWNGRADE complete: deputy_owner_id column removed from teams")
    finally:
        conn.close()
