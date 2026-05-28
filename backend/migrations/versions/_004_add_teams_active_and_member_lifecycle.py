"""Stage 0 补充: teams.is_active + team_members.is_active + team_members.left_at

迁移 ID: 004
依赖: 001-003
"""

import sqlite3
import os

MIGRATION_ID = "004_add_teams_active_and_member_lifecycle"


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
        c = conn.cursor()
        for stmt in [
            "ALTER TABLE teams ADD COLUMN is_active BOOLEAN DEFAULT 1 NOT NULL",
            "ALTER TABLE team_members ADD COLUMN is_active BOOLEAN DEFAULT 1 NOT NULL",
            "ALTER TABLE team_members ADD COLUMN left_at DATETIME",
        ]:
            try:
                c.execute(stmt)
            except sqlite3.OperationalError as e:
                if "duplicate column name" not in str(e).lower():
                    raise
        c.execute("UPDATE team_members SET is_active = 1 WHERE is_active IS NULL")
        c.execute("UPDATE teams SET is_active = 1 WHERE is_active IS NULL")
        conn.commit()
        print(f"[{MIGRATION_ID}] UPGRADE complete")
    finally:
        conn.close()
