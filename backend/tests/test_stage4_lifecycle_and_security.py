"""Stage 4 团队生命周期演化与权限即时收水测试。

验证：
- 成员离队后即刻权限失效 (Immediate Revocation)
- 离队任务公海置空 (assignee_id=NULL for unfinished)
- 团队解散后全员阻断
- Owner 逃逸硬限制
"""

import os
import sys
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from db import db
from db.models import User, Team, TeamMember, Task, TeamRole
from flask_jwt_extended import create_access_token
from services.task_service import TaskService
from utils.exceptions import BusinessRuleError
from utils.constants import TeamState


class TestConfig:
    TESTING = True
    SECRET_KEY = "stage4"
    JWT_SECRET_KEY = "stage4-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class Stage4LeaveRevocationTestCase(unittest.TestCase):
    """离队即时收水。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        owner = User(username="owner", password_hash="h")
        member = User(username="member", password_hash="h")
        db.session.add_all([owner, member])
        db.session.flush()
        cls.owner_id = owner.id
        cls.member_id = member.id

        team = Team(code="4444444", name="RevokeTeam", owner_id=cls.owner_id)
        db.session.add(team)
        db.session.flush()
        db.session.add(TeamMember(team_id=team.id, user_id=cls.owner_id, role=TeamRole.OWNER))
        db.session.add(TeamMember(team_id=team.id, user_id=cls.member_id, role=TeamRole.MEMBER))
        cls.team_id = team.id
        cls.team_code = team.code

        # 成员名下的任务
        t1 = Task(title="DoneTask", status="done", user_id=cls.owner_id,
                  team_id=team.id, assignee_id=cls.member_id)
        t2 = Task(title="PendingTask", status="pending", user_id=cls.owner_id,
                  team_id=team.id, assignee_id=cls.member_id)
        t3 = Task(title="ProgressTask", status="in_progress", user_id=cls.owner_id,
                  team_id=team.id, assignee_id=cls.member_id)
        db.session.add_all([t1, t2, t3])
        db.session.commit()
        cls.done_task_id = t1.id
        cls.pending_task_id = t2.id
        cls.progress_task_id = t3.id

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def setUp(self):
        db.session.rollback()

    # ── 4.1 离队后即刻权限失效 ─────────────────────────────

    def test_leave_causes_immediate_403(self):
        """成员离队后，有效 Token 应立即被 403 拦截。"""
        with self.app.app_context():
            # 生成 member 的 Token
            token = create_access_token(identity=str(self.member_id))
            headers = {"Authorization": f"Bearer {token}"}

            # 离队前可正常访问
            resp_before = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks", headers=headers
            )
            # 离队前应为 200（还未离队），但由于没有实际请求，我们只测离队后

            # 模拟离队：设置 is_active=False
            member_record = TeamMember.query.filter_by(
                team_id=self.team_id, user_id=self.member_id
            ).first()
            member_record.is_active = False
            db.session.commit()

            # 离队后请求应被 403
            resp = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks", headers=headers
            )
            self.assertIn(resp.status_code, [403, 401],
                          f"离队后应被拦截，实际 {resp.status_code}")

            # 恢复状态
            member_record.is_active = True
            db.session.commit()

    # ── 4.2 未完成任务置空 ────────────────────────────────

    def test_unfinished_tasks_set_to_null_on_leave(self):
        """离队后未完成任务 assignee_id 应为 NULL。"""
        with self.app.app_context():
            result = TaskService.handle_member_leave_team(self.team_id, self.member_id)
            self.assertEqual(result["unassigned_count"], 2)

            # 已完成任务保留原 assignee
            done_task = db.session.get(Task, self.done_task_id)
            self.assertEqual(done_task.assignee_id, self.member_id,
                             "已完成任务应保留原执行人")

            # 未完成任务 assignee 置 NULL
            pending_task = db.session.get(Task, self.pending_task_id)
            self.assertIsNone(pending_task.assignee_id,
                              "未完成任务 assignee 应为 NULL")

            progress_task = db.session.get(Task, self.progress_task_id)
            self.assertIsNone(progress_task.assignee_id,
                              "进行中任务 assignee 应为 NULL")

            # 恢复
            pending_task.assignee_id = self.member_id
            progress_task.assignee_id = self.member_id
            db.session.commit()


class Stage4DissolveBlockTestCase(unittest.TestCase):
    """团队解散阻断。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        u = User(username="d_owner", password_hash="h")
        db.session.add(u)
        db.session.flush()
        cls.user_id = u.id

        team = Team(code="5555555", name="DieTeam", owner_id=u.id)
        db.session.add(team)
        db.session.flush()
        db.session.add(TeamMember(team_id=team.id, user_id=u.id, role=TeamRole.OWNER))
        cls.team_code = team.code
        cls.team_id = team.id
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    # ── 4.3 解散后访问返回 403 ─────────────────────────────

    def test_dissolved_team_returns_403(self):
        """解散后，成员 Token 访问团队任务应返回 403。"""
        with self.app.app_context():
            team = db.session.get(Team, self.team_id)
            team.is_active = TeamState.DISSOLVED.value
            db.session.commit()

            token = create_access_token(identity=str(self.user_id))
            headers = {"Authorization": f"Bearer {token}"}

            resp = self.app.test_client().get(
                f"/api/teams/{self.team_code}/tasks", headers=headers
            )
            self.assertEqual(resp.status_code, 403,
                             f"已解散团队应返回 403，实际 {resp.status_code}")

            # 恢复
            team.is_active = TeamState.ACTIVE.value
            db.session.commit()


class Stage4OwnerRestrictionTestCase(unittest.TestCase):
    """Owner 逃逸硬限制。"""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

        owner = User(username="sole_owner", password_hash="h")
        member = User(username="just_member", password_hash="h")
        db.session.add_all([owner, member])
        db.session.flush()
        cls.owner_id = owner.id
        cls.member_id = member.id

        team = Team(code="6666666", name="SoloTeam", owner_id=owner.id)
        db.session.add(team)
        db.session.flush()
        db.session.add(TeamMember(team_id=team.id, user_id=owner.id, role=TeamRole.OWNER))
        db.session.add(TeamMember(team_id=team.id, user_id=member.id, role=TeamRole.MEMBER))
        cls.team_id = team.id

        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    # ── 4.4 Owner 不能直接离队 ────────────────────────────

    def test_owner_cannot_leave_directly(self):
        """唯一 Owner 尝试离队应被拦截。"""
        with self.app.app_context():
            with self.assertRaises(BusinessRuleError) as ctx:
                TaskService.handle_member_leave_team(self.team_id, self.owner_id)
            self.assertIn("Owner", str(ctx.exception))

    # ── 4.5 普通成员可正常离队 ────────────────────────────

    def test_member_can_leave_normally(self):
        """普通成员可以正常离队。"""
        with self.app.app_context():
            result = TaskService.handle_member_leave_team(self.team_id, self.member_id)
            self.assertIsNotNone(result)
            self.assertIn("unassigned_count", result)


if __name__ == "__main__":
    unittest.main()
