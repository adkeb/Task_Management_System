import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from services.task_service import TaskService


class TaskServiceUpdateTestCase(unittest.TestCase):
    """验证团队任务更新的服务层权限控制。"""

    def _make_assigned_team_task(self):
        return SimpleNamespace(
            id=1,
            title='旧标题',
            description='旧描述',
            status='pending',
            priority='medium',
            deadline=None,
            tag_id=None,
            team_id=10,
            assignee_id=2,
            updated_at=None,
            dependencies=SimpleNamespace(all=lambda: []),
        )

    @patch('services.task_service.db.session.commit')
    @patch('services.task_service.get_user_role_in_team', return_value='member')
    @patch('services.task_service.TaskService.get_task_by_id')
    def test_member_can_update_own_assigned_task_status(self, mock_get_task, mock_role, mock_commit):
        task = self._make_assigned_team_task()
        mock_get_task.return_value = task

        updated_task = TaskService.update_task(1, 2, {'status': 'done'}, route_team_id=10)

        self.assertEqual('done', updated_task.status)
        self.assertEqual('旧标题', updated_task.title)
        mock_role.assert_called_once_with(2, 10)
        mock_commit.assert_called_once()

    @patch('services.task_service.get_user_role_in_team', return_value='member')
    @patch('services.task_service.TaskService.get_task_by_id')
    def test_member_cannot_update_team_task_title(self, mock_get_task, _mock_role):
        task = self._make_assigned_team_task()
        mock_get_task.return_value = task

        with self.assertRaises(PermissionError) as context:
            TaskService.update_task(1, 2, {'title': '非法改标题'}, route_team_id=10)

        self.assertIn('只能修改任务状态', str(context.exception))


if __name__ == '__main__':
    unittest.main()
