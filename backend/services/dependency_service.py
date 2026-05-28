"""依赖图服务 — 图基础接口、DFS 环路检测、DTO 序列化。

设计原则：
- 图结构操作收拢于此，不污染 Task 模型。
- DFS 算法与深度防御一体化，杜绝长链路爆栈。
- 序列化是纯 DTO 层职责。
"""

from db import db
from db.models import Task
from utils.exceptions import BusinessRuleError

MAX_DEPTH = 20


class DependencyService:
    """统一的依赖图服务。"""

    # ── 图基础接口（仓储层） ──────────────────────────────

    @staticmethod
    def get_predecessors(task_id):
        """返回 task_id 的所有直接前置任务实体列表。"""
        task = db.session.get(Task, task_id)
        if task is None:
            raise ValueError(f"任务 {task_id} 不存在")
        return task.dependencies.all()

    @staticmethod
    def get_successors(task_id):
        """返回 task_id 的所有直接后继任务实体列表。"""
        task = db.session.get(Task, task_id)
        if task is None:
            raise ValueError(f"任务 {task_id} 不存在")
        return task.dependent_tasks.all()

    @staticmethod
    def is_dependent(task_id, depends_on_id):
        """判定 task_id 是否依赖 depends_on_id（直接边）。"""
        task = db.session.get(Task, task_id)
        if task is None:
            return False
        return task.dependencies.filter(
            Task.id == depends_on_id
        ).first() is not None

    # ── DFS 环路检测（含深度防御） ────────────────────────

    @staticmethod
    def has_circular_dependency(task_id, depends_on_id):
        """DFS 检测添加 (task_id -> depends_on_id) 边是否形成环路。

        遍历策略：从 depends_on_id 出发沿后继链 DFS 搜索，
        若遇 task_id 则环路成立；若搜索深度 > MAX_DEPTH 则阻断。

        Raises:
            BusinessRuleError: 环路或深度超限时抛出。
        """
        if task_id == depends_on_id:
            raise BusinessRuleError("A task cannot depend on itself")

        def _dfs(current_id, visited, depth):
            if depth >= MAX_DEPTH:
                raise BusinessRuleError(
                    f"Dependency chain exceeds maximum allowed depth of {MAX_DEPTH}"
                )
            if current_id == task_id:
                raise BusinessRuleError("Circular dependency detected")
            if current_id in visited:
                return
            visited.add(current_id)

            predecessors = DependencyService.get_predecessors(current_id)
            for pred in predecessors:
                _dfs(pred.id, set(visited), depth + 1)

        _dfs(depends_on_id, set(), 0)

    # ── 作用域安全校验 ────────────────────────────────────

    @staticmethod
    def validate_dependency_scope(task, depends_on):
        """校验两个任务的依赖作用域合法性。

        规则：
        - 禁止自环。
        - 个人任务只能依赖同一用户的个人任务。
        - 团队任务只能依赖同团队的任务。
        - 禁止跨作用域混合。

        Raises:
            BusinessRuleError: 违反任一规则时抛出。
        """
        if task.id == depends_on.id:
            raise BusinessRuleError("A task cannot depend on itself")

        task_is_team = task.team_id is not None
        dep_is_team = depends_on.team_id is not None

        if task_is_team != dep_is_team:
            raise BusinessRuleError("不能跨作用域建立依赖：个人任务与团队任务不可互相依赖")

        if task_is_team:
            if task.team_id != depends_on.team_id:
                raise BusinessRuleError("团队任务只能依赖同一团队的任务")
        else:
            if task.user_id != depends_on.user_id:
                raise BusinessRuleError("个人任务只能依赖自己的其他任务")

    # ── DTO 视图转化 ──────────────────────────────────────

    @staticmethod
    def get_dependency_graph(task_id):
        """提取任务的前置与后继物理实体列表。"""
        task = db.session.get(Task, task_id)
        if task is None:
            raise ValueError(f"任务 {task_id} 不存在")
        predecessors = task.dependencies.all()
        successors = task.dependent_tasks.all()
        return predecessors, successors

    @staticmethod
    def serialize_dependency_tree(task):
        """将任务的依赖图序列化为前端可消费的 DTO 结构。"""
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
