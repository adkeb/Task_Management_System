"""Stage 0: 为 team_member 表增加生命周期字段 (is_active, left_at)

迁移 ID: 001
依赖: Lab2 原始 schema (team_members 含 user_id, team_id, role, joined_at)
目标: 无损增加 is_active 与 left_at 字段，存量数据自动补齐默认值
"""

import sqlite3
import os

MIGRATION_ID = "001_add_team_member_lifecycle"
MIGRATION_LABEL = "Add is_active and left_at columns to team_member"


def _get_db_path(app):
    """从 Flask app 配置中提取 SQLite 数据库文件路径。"""
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if uri.startswith("sqlite:///"):
        db_path = uri[len("sqlite:///"):]
        if not os.path.isabs(db_path):
            from flask import current_app
            db_path = os.path.join(app.instance_path, db_path)
        return db_path
    return None


def upgrade(app):
    """执行前向迁移：增加 is_active 与 left_at 列，并修复存量数据。

    幂等性保证：若列已存在（sqlite3.OperationalError），静默跳过。
    """
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()

        # 0.1: 增加 is_active 列（带默认值 1）
        try:
            cursor.execute(
                "ALTER TABLE team_members ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"
            )
        except sqlite3.OperationalError as e:
            if "duplicate column name" not in str(e).lower():
                raise

        # 0.2: 增加 left_at 列（允许 NULL）
        try:
            cursor.execute(
                "ALTER TABLE team_members ADD COLUMN left_at DATETIME"
            )
        except sqlite3.OperationalError as e:
            if "duplicate column name" not in str(e).lower():
                raise

        # 0.3: 幂等存量数据修复
        cursor.execute(
            "UPDATE team_members SET is_active = 1 WHERE is_active IS NULL"
        )

        conn.commit()
        print(f"[{MIGRATION_ID}] UPGRADE complete: is_active and left_at columns added to team_members")
    finally:
        conn.close()


def downgrade(app):
    """执行回滚：移除 is_active 与 left_at 列。

    SQLite 不支持 DROP COLUMN（3.35 之前），采用表重建策略：
    1. 创建不含目标列的临时表
    2. 复制数据
    3. 删除旧表
    4. 重命名临时表
    """
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS _team_members_old (
                user_id INTEGER NOT NULL,
                team_id INTEGER NOT NULL,
                role VARCHAR(20) NOT NULL,
                joined_at DATETIME,
                PRIMARY KEY (user_id, team_id),
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (team_id) REFERENCES teams (id)
            )
        """)

        cursor.execute("""
            INSERT OR IGNORE INTO _team_members_old (user_id, team_id, role, joined_at)
            SELECT user_id, team_id, role, joined_at FROM team_members
        """)

        cursor.execute("DROP TABLE team_members")
        cursor.execute("ALTER TABLE _team_members_old RENAME TO team_members")

        conn.commit()
        print(f"[{MIGRATION_ID}] DOWNGRADE complete: is_active and left_at columns removed from team_members")
    finally:
        conn.close()
