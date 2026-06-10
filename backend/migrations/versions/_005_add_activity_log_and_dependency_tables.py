"""Lab4: 补齐旧 SQLite 库缺失的依赖表与操作日志表。

迁移 ID: 005
依赖: Lab3/Lab4 模型定义
目标: 非破坏性创建 task_dependencies 与 activity_log，保留存量数据。
"""

import os
import sqlite3

MIGRATION_ID = "005_add_activity_log_and_dependency_tables"


def _get_db_path(app):
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if uri.startswith("sqlite:///"):
        db_path = uri[len("sqlite:///"):]
        if not os.path.isabs(db_path):
            db_path = os.path.join(app.instance_path, db_path)
        return db_path
    return None


def upgrade(app):
    """执行前向迁移，缺表时创建；重复执行保持幂等。"""
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_dependencies (
                task_id INTEGER NOT NULL,
                depends_on_id INTEGER NOT NULL,
                PRIMARY KEY (task_id, depends_on_id),
                FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE,
                FOREIGN KEY (depends_on_id) REFERENCES tasks (id) ON DELETE CASCADE,
                CHECK (task_id != depends_on_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id INTEGER NOT NULL,
                actor_name VARCHAR(20) NOT NULL,
                log_type VARCHAR(20) NOT NULL,
                target_id INTEGER NOT NULL,
                content VARCHAR(500) NOT NULL,
                scope VARCHAR(10) NOT NULL,
                team_id INTEGER,
                created_at DATETIME
            )
        """)
        conn.commit()
        print(f"[{MIGRATION_ID}] UPGRADE complete: task_dependencies and activity_log ready")
    finally:
        conn.close()


def downgrade(app):
    """回滚本迁移创建的表。"""
    db_path = _get_db_path(app)
    if db_path is None:
        raise RuntimeError("仅支持 SQLite 数据库迁移")

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS activity_log")
        cursor.execute("DROP TABLE IF EXISTS task_dependencies")
        conn.commit()
        print(f"[{MIGRATION_ID}] DOWNGRADE complete: tables removed")
    finally:
        conn.close()
