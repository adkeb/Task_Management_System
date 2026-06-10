import logging
from flask import has_app_context
from db.models import ActivityLog, ActivityLogType, ActivityLogScope, User
from db.database import db

logger = logging.getLogger(__name__)


class TaskLogService:
    """任务操作日志服务——非阻塞写入，失败不影响主业务"""

    @staticmethod
    def log_create(task, actor_id):
        content = f"创建了任务「{task.title}」"
        TaskLogService._write_log(
            actor_id=actor_id,
            log_type=ActivityLogType.CREATE,
            target_id=task.id,
            content=content,
            scope=ActivityLogScope.PERSONAL if task.team_id is None else ActivityLogScope.TEAM,
            team_id=task.team_id,
        )

    @staticmethod
    def log_status_change(task, old_status, new_status, actor_id):
        content = f"将任务状态从 {old_status} 修改为 {new_status}"
        TaskLogService._write_log(
            actor_id=actor_id,
            log_type=ActivityLogType.UPDATE_STATUS,
            target_id=task.id,
            content=content,
            scope=ActivityLogScope.PERSONAL if task.team_id is None else ActivityLogScope.TEAM,
            team_id=task.team_id,
        )

    @staticmethod
    def get_logs(task_id):
        return (
            ActivityLog.query
            .filter_by(target_id=task_id)
            .order_by(ActivityLog.created_at.desc())
            .all()
        )

    @staticmethod
    def _write_log(actor_id, log_type, target_id, content, scope, team_id):
        try:
            actor = db.session.get(User, actor_id)
            actor_name = actor.username if actor else f"用户#{actor_id}"
            log_entry = ActivityLog(
                actor_id=actor_id,
                actor_name=actor_name,
                log_type=log_type,
                target_id=target_id,
                content=content,
                scope=scope,
                team_id=team_id,
            )
            db.session.add(log_entry)
            db.session.commit()
        except Exception:
            if has_app_context():
                try:
                    db.session.rollback()
                except Exception:
                    logger.debug("跳过操作日志事务回滚", exc_info=True)
            logger.exception("写入操作日志失败: target_id=%s, log_type=%s", target_id, log_type)
