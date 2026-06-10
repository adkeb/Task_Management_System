import os
import sys
import unittest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from flask_jwt_extended import create_access_token

from app import create_app
from db import db
from db.models import User


class Lab4LogApiTestConfig:
    TESTING = True
    SECRET_KEY = "lab4-log-test-secret"
    JWT_SECRET_KEY = "lab4-log-test-jwt"
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ["http://localhost:5173"]


class Lab4TaskLogApiTestCase(unittest.TestCase):
    """验证 Lab4 个人任务操作日志的核心 API 行为。"""

    def setUp(self):
        self.app = create_app(Lab4LogApiTestConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            db.session.add_all([
                User(id=1, username="alice", password_hash="hash_a"),
                User(id=2, username="bob", password_hash="hash_b"),
            ])
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _auth_header(self, user_id):
        with self.app.app_context():
            token = create_access_token(identity=str(user_id))
        return {"Authorization": f"Bearer {token}"}

    def test_create_and_status_update_logs_are_returned_desc(self):
        create_response = self.client.post(
            "/api/tasks",
            json={
                "title": "Lab4 日志任务",
                "description": "验证创建和状态变更日志",
                "status": "pending",
                "priority": "medium",
            },
            headers=self._auth_header(1),
        )
        self.assertEqual(201, create_response.status_code)
        task_id = create_response.get_json()["id"]

        update_response = self.client.put(
            f"/api/tasks/{task_id}",
            json={"status": "in_progress"},
            headers=self._auth_header(1),
        )
        self.assertEqual(200, update_response.status_code)

        logs_response = self.client.get(
            f"/api/tasks/{task_id}/logs",
            headers=self._auth_header(1),
        )
        self.assertEqual(200, logs_response.status_code)

        logs = logs_response.get_json()
        self.assertEqual(2, len(logs))
        self.assertEqual("UPDATE_STATUS", logs[0]["log_type"])
        self.assertEqual("CREATE", logs[1]["log_type"])
        self.assertEqual("alice", logs[0]["actor_name"])
        self.assertEqual("PERSONAL", logs[0]["scope"])
        self.assertIn("pending", logs[0]["content"])
        self.assertIn("in_progress", logs[0]["content"])

    def test_info_update_and_dependency_change_logs_are_recorded(self):
        main_response = self.client.post(
            "/api/tasks",
            json={
                "title": "主任务",
                "description": "修改前描述",
                "status": "pending",
                "priority": "medium",
            },
            headers=self._auth_header(1),
        )
        dep_response = self.client.post(
            "/api/tasks",
            json={
                "title": "前置任务",
                "status": "pending",
                "priority": "low",
            },
            headers=self._auth_header(1),
        )
        self.assertEqual(201, main_response.status_code)
        self.assertEqual(201, dep_response.status_code)
        task_id = main_response.get_json()["id"]
        dep_id = dep_response.get_json()["id"]

        update_response = self.client.put(
            f"/api/tasks/{task_id}",
            json={
                "title": "主任务-修改后",
                "description": "修改后描述",
                "priority": "high",
            },
            headers=self._auth_header(1),
        )
        self.assertEqual(200, update_response.status_code)

        add_dependency_response = self.client.post(
            f"/api/tasks/{task_id}/dependencies/{dep_id}",
            headers=self._auth_header(1),
        )
        self.assertEqual(200, add_dependency_response.status_code)

        logs_response = self.client.get(
            f"/api/tasks/{task_id}/logs",
            headers=self._auth_header(1),
        )
        self.assertEqual(200, logs_response.status_code)

        logs = logs_response.get_json()
        log_types = [log["log_type"] for log in logs]
        self.assertIn("UPDATE_INFO", log_types)
        self.assertIn("DEPENDENCY_CHANGE", log_types)
        info_log = next(log for log in logs if log["log_type"] == "UPDATE_INFO")
        dependency_log = next(log for log in logs if log["log_type"] == "DEPENDENCY_CHANGE")
        self.assertIn("标题", info_log["content"])
        self.assertIn("优先级", info_log["content"])
        self.assertIn("前置任务", dependency_log["content"])

    def test_other_user_cannot_read_personal_task_logs(self):
        create_response = self.client.post(
            "/api/tasks",
            json={
                "title": "Alice 私有任务",
                "status": "pending",
                "priority": "medium",
            },
            headers=self._auth_header(1),
        )
        self.assertEqual(201, create_response.status_code)
        task_id = create_response.get_json()["id"]

        logs_response = self.client.get(
            f"/api/tasks/{task_id}/logs",
            headers=self._auth_header(2),
        )

        self.assertEqual(403, logs_response.status_code)
        self.assertIn("无权访问", logs_response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
