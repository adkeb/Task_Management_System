"""依赖图服务 — 提供图提取与 DTO 序列化，保持 Task 模型纯净。"""

from db import db
from db.models import Task


class DependencyService:
    """统一的依赖图抽取与视图转化服务。

    设计原则：
    - 图结构操作（增/删/查）收拢于此，不污染 Task 模型。
    - 序列化是纯 DTO 层职责，禁止在 Model.to_dict() 中混合图逻辑。
    """

    @staticmethod
    def get_dependency_graph(task_id):
        """提取任务的前置与后继物理实体列表。

        Returns:
            (predecessors, successors): 两个 Task ORM 实例列表。
        """
        task = db.session.get(Task, task_id)
        if task is None:
            raise ValueError(f"任务 {task_id} 不存在")

        predecessors = task.dependencies.all()
        successors = task.dependent_tasks.all()
        return predecessors, successors

    @staticmethod
    def serialize_dependency_tree(task):
        """将任务的依赖图序列化为前端可消费的 DTO 结构。

        Args:
            task: Task ORM 实例

        Returns:
            dict: {"predecessors": [...], "successors": [...]}
        """
        predecessors, successors = DependencyService.get_dependency_graph(task.id)

        def _node(t):
            return {
                "id": t.id,
                "title": t.title,
                "status": t.status,
                "deadline": t.deadline.isoformat() if t.deadline else None,
            }

        return {
            "predecessors": [_node(t) for t in predecessors],
            "successors": [_node(t) for t in successors],
        }
