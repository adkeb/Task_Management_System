import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from flask_jwt_extended import create_access_token

from app import create_app
from db import db
from db.models import User


class ApiTestConfig:
    TESTING = True
    SECRET_KEY = 'test-secret'
    JWT_SECRET_KEY = 'test-jwt-secret'
    JWT_TOKEN_LOCATION = ['headers']
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = ['http://localhost:5173']


class TeamTaskApiTestCase(unittest.TestCase):
    """验证团队任务 API 的响应与服务层调用契约。"""

    def setUp(self):
        self.app = create_app(ApiTestConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            user = User(id=1, username='tester', password_hash='hash')
            db.session.add(user)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _auth_header(self, user_id=1):
        with self.app.app_context():
            token = create_access_token(identity=str(user_id))
        return {'Authorization': f'Bearer {token}'}

    @patch('api.teams_tasks.TaskService.create_task')
    @patch('api.teams_tasks._resolve_team')
    def test_create_team_task_success(self, mock_resolve_team, mock_create_task):
        team = SimpleNamespace(id=7)
        task = SimpleNamespace(to_dict=lambda: {'id': 3, 'title': '团队任务', 'team_id': 7})
        mock_resolve_team.return_value = (team, None)
        mock_create_task.return_value = task

        response = self.client.post(
            '/api/teams/7654321/tasks',
            json={'title': '团队任务'},
            headers=self._auth_header(user_id=1),
        )

        self.assertEqual(201, response.status_code)
        self.assertEqual('团队任务', response.get_json()['title'])
        mock_create_task.assert_called_once_with(1, {'title': '团队任务', 'team_id': 7})

    @patch('api.teams_tasks.TaskService.create_task')
    @patch('api.teams_tasks._resolve_team')
    def test_create_team_task_returns_bad_request_for_invalid_payload(self, mock_resolve_team, mock_create_task):
        mock_resolve_team.return_value = (SimpleNamespace(id=7), None)
        mock_create_task.side_effect = ValueError('标题不能为空')

        response = self.client.post(
            '/api/teams/7654321/tasks',
            json={},
            headers=self._auth_header(user_id=1),
        )

        self.assertEqual(400, response.status_code)
        self.assertEqual('标题不能为空', response.get_json()['error'])


if __name__ == '__main__':
    unittest.main()
