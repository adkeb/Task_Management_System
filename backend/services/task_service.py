# services/task_service.py
import math
from db.models import Task, TeamMember, TeamRole, Tag, Team
from db import db
from datetime import datetime, timezone
import logging
from sqlalchemy import case, nullslast

logger = logging.getLogger(__name__)
from sqlalchemy.orm import joinedload
from utils.constants import (
    DEFAULT_STATUS,
    DEFAULT_PRIORITY,
    DEFAULT_TAG_COLOR,
    TITLE_MAX_LENGTH,
    TASK_DESCRIPTION_MAX_LENGTH,
    DEFAULT_PAGE,
    DEFAULT_PAGE_SIZE,
    TaskStatus,
    TaskPriority,
)
from utils.exceptions import NotFoundError, BusinessRuleError
from services.utils import get_user_role_in_team
from services.dependency_service import DependencyService
from services.task_log_service import TaskLogService

class TaskService:
    # 冗余代码：角色查询已抽取到 services/utils.py，保留旧实现说明来源。
    # @staticmethod
    # def _get_user_role_in_team(user_id, team_id):
    #     if not team_id:
    #         return None
    #     membership = TeamMember.query.filter_by(user_id=user_id, team_id=team_id).first()
    #     return membership.role if membership else None

    @staticmethod
    def _normalize_optional_int(value, field_name):
        """将前端传入的可选 ID 归一化为 int 或 None。"""
        if value in (None, ''):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{field_name} 必须是整数")

    @staticmethod
    def _validate_task_data(data):
        """统一校验任务的基础字段规范"""
        if data is None:
            raise ValueError("任务数据不能为空")

        # 标题长度校验
        title = data.get('title')
        if isinstance(title, str):
            title = title.strip()
        if not title:
            raise ValueError("标题不能为空")
        if len(title) > TITLE_MAX_LENGTH:
            raise ValueError(f"标题长度不能超过 {TITLE_MAX_LENGTH} 个字符")
        
        # 描述长度校验
        description = data.get('description', '')
        if description is None:
            description = ''
        if description and len(description) > TASK_DESCRIPTION_MAX_LENGTH:
            raise ValueError(f"描述长度不能超过 {TASK_DESCRIPTION_MAX_LENGTH} 个字符")
        
        # 状态合法性校验 (利用枚举的 values)
        status = data.get('status', DEFAULT_STATUS)
        if status and status not in TaskStatus.ALL:
            raise ValueError("无效的状态值")
            
        # 优先级合法性校验
        priority = data.get('priority', DEFAULT_PRIORITY)
        if priority and priority not in TaskPriority.ALL:
            raise ValueError("无效的优先级")
        
        return {
            'title': title,
            'description': description,
            'status': status,
            'priority': priority,
        }
        
    @staticmethod
    def _validate_tag_scope(tag_id, user_id, team_id):
        """核心：校验标签是否属于正确的个人或团队"""
        tag_id = TaskService._normalize_optional_int(tag_id, 'tag_id')
        if tag_id is None or tag_id == 0:
            return
        
        tag = db.session.get(Tag, tag_id)
        if not tag:
            raise ValueError("所选标签不存在")
        
        if team_id:
            # 团队任务：标签必须属于该团队
            if tag.team_id != team_id:
                raise PermissionError("该标签不属于当前团队")
        else:
            # 个人任务：标签必须属于该用户
            if tag.user_id != user_id:
                raise PermissionError("该标签不属于当前用户")
            
    @staticmethod
    def _validate_deadline(data):
        """校验截止日期的合法性"""
        deadline = data.get('deadline')
        if deadline:
            try:
                return datetime.fromisoformat(str(deadline).replace('Z', '+00:00'))
            except (TypeError, ValueError):
                raise ValueError("截止日期格式错误，应为 ISO 8601 格式")
        return None

    @staticmethod
    def _validate_assignee_in_team(assignee_id, team_id):
        """校验团队任务执行人必须是该团队成员。"""
        normalized_assignee_id = TaskService._normalize_optional_int(assignee_id, 'assignee_id')
        if normalized_assignee_id is None:
            return None

        membership = TeamMember.query.filter_by(user_id=normalized_assignee_id, team_id=team_id).first()
        if not membership:
            raise ValueError("执行者不在该团队中")
        return normalized_assignee_id
            
    @staticmethod
    def create_task(user_id, data):
        """创建个人任务或团队任务，并在服务层强制校验角色和字段合法性。"""
        if data is None:
            raise ValueError("任务数据不能为空")

        team_id = TaskService._normalize_optional_int(data.get('team_id'), 'team_id')
        assignee_id = TaskService._normalize_optional_int(data.get('assignee_id'), 'assignee_id')
        # 团队任务权限校验
        if team_id:
            role = get_user_role_in_team(user_id, team_id)
            if not role or role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
                raise PermissionError("只有团队拥有者或管理员可以创建团队任务")
            assignee_id = TaskService._validate_assignee_in_team(assignee_id, team_id)
        else:
            if assignee_id:
                raise ValueError("个人任务不能指定执行者")
        
        validated_data = TaskService._validate_task_data(data)

        tag_id = TaskService._normalize_optional_int(data.get('tag_id'), 'tag_id')
        TaskService._validate_tag_scope(tag_id, user_id, team_id)

        # 转换截止日期格式
        deadline = TaskService._validate_deadline(data)

        new_task = Task(
            title=validated_data['title'],
            description=validated_data['description'],
            status=validated_data['status'],
            priority=validated_data['priority'],
            deadline=deadline,
            user_id=user_id, # 创建者
            assignee_id=assignee_id, # 执行者
            team_id=team_id,
            tag_id=tag_id
        )
        db.session.add(new_task)
        db.session.commit()
        TaskLogService.log_create(new_task, user_id)
        return new_task

    @staticmethod
    def delete_task(task_id, user_id, is_personal=False, route_team_id=None):
        """删除任务；个人任务仅创建者可删，团队任务仅 Owner/Admin 可删。"""
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=is_personal, route_team_id=route_team_id)

        if not task:
            raise NotFoundError("任务不存在")

        # 团队任务删除权限
        if task.team_id:
            role = get_user_role_in_team(user_id, task.team_id)
            if role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
                raise PermissionError("只有团队拥有者或管理员可以删除任务")
        else:
            # 个人任务只能由创建者删除
            if task.user_id != user_id:
                raise PermissionError("无权删除他人的个人任务")

        db.session.delete(task)
        db.session.commit()

    @staticmethod
    def get_task_by_id(task_id, user_id, is_personal=False, route_team_id=None):
        """获取任务并校验用户是否有权访问（个人任务或所属团队任务）"""
        task = db.session.get(Task, task_id)
        if not task:
            raise NotFoundError("任务不存在")
        
        # 路由上下文隔离校验 
        if is_personal and task.team_id is not None:
            raise PermissionError("团队任务请在团队空间操作")
        if route_team_id is not None and task.team_id != route_team_id:
            raise ValueError("路径参数与任务归属不匹配")
        
        # 权限校验：如果是团队任务，用户必须是成员
        if task.team_id:
            membership = get_user_role_in_team(user_id, task.team_id)
            if not membership:
                raise PermissionError("无权访问该团队任务")
        else:
            # 个人任务：必须是创建者
            if task.user_id != user_id:
                raise PermissionError("无权访问该个人任务")
        return task

    @staticmethod
    def update_task(task_id, user_id, data, is_personal=False, route_team_id=None):
        """检查权限后进行任务更新"""
        if data is None:
            raise ValueError("任务数据不能为空")

        task = TaskService.get_task_by_id(task_id, user_id, is_personal=is_personal, route_team_id=route_team_id)
        if not task:
            raise NotFoundError("任务不存在或无权访问")

        old_status = task.status
        info_fields = ['title', 'description', 'priority', 'deadline', 'tag_id']
        old_info_values = {field: getattr(task, field) for field in info_fields}

        # 权限防御逻辑：过滤允许修改的字段
        allowed_keys = ['title', 'description', 'status', 'priority', 'deadline', 'tag_id', 'assignee_id']
        # 确定权限范围
        role = None
        if task.team_id:
            role = get_user_role_in_team(user_id, task.team_id)
        # 针对团队任务中的 MEMBER 限制
        if task.team_id and role == TeamRole.MEMBER.value:
            # 只有分配给自己且仅限修改状态
            if task.assignee_id != user_id:
                raise PermissionError("只能操作分配给自己的任务")
            requested_mutable_keys = {key for key in data.keys() if key in allowed_keys}
            if requested_mutable_keys - {'status'}:
                raise PermissionError("团队成员只能修改任务状态")
            allowed_keys = ['status']

        # 剔除不允许修改的字段
        update_data = {k: v for k, v in data.items() if k in allowed_keys}

        if not task.team_id:
            assignee_id = TaskService._normalize_optional_int(update_data.get('assignee_id'), 'assignee_id')
            if assignee_id is not None:
                raise ValueError("个人任务不能指定执行者")
            update_data.pop('assignee_id', None)

        if task.team_id and 'assignee_id' in update_data:
            update_data['assignee_id'] = TaskService._validate_assignee_in_team(
                update_data['assignee_id'],
                task.team_id
            )

        if 'tag_id' in update_data:
            update_data['tag_id'] = TaskService._normalize_optional_int(update_data['tag_id'], 'tag_id')

        # 数据合并与校验
        # 将原有数据与新传入的数据合并，送入 _validate_task_data 进行整体合法性校验
        merged_data = {
            'title': update_data.get('title', task.title),
            'description': update_data.get('description', task.description),
            'status': update_data.get('status', task.status),
            'priority': update_data.get('priority', task.priority),
        }
        
        TaskService._validate_task_data(merged_data)

        # 单独校验标签归属权 
        if 'tag_id' in update_data:
            TaskService._validate_tag_scope(update_data['tag_id'], user_id, task.team_id)

        if 'deadline' in update_data:
            update_data['deadline'] = TaskService._validate_deadline(update_data)

        # DONE 状态切换前的悲观锁拦截（与写入在同一事务内）
        if 'status' in update_data and update_data['status'] == TaskStatus.DONE:
            TaskService._lock_and_verify_done(task)

        # 反向完成阻塞：DONE → 非DONE 时检查后继任务
        if 'status' in update_data and task.status == TaskStatus.DONE and update_data['status'] != TaskStatus.DONE:
            successors = DependencyService.get_successors(task.id)
            done_successors = [s for s in successors if s.status == TaskStatus.DONE]
            if done_successors:
                titles = ", ".join(f"#{s.id} {s.title}" for s in done_successors)
                raise BusinessRuleError(
                    f"无法回退状态：存在 {len(done_successors)} 个已完成的后继任务依赖此任务（{titles}）"
                )

        # 执行更新
        if 'title' in update_data:
            task.title = update_data['title']
        if 'description' in update_data:
            task.description = update_data['description']
        if 'status' in update_data:
            task.status = update_data['status']
        if 'priority' in update_data:
            task.priority = update_data['priority']
        if 'tag_id' in update_data:
            task.tag_id = update_data['tag_id']
        if 'deadline' in update_data:
            task.deadline = update_data['deadline']
        if 'assignee_id' in update_data:
            task.assignee_id = update_data['assignee_id']

        task.updated_at = datetime.now(timezone.utc)
        db.session.commit()

        if 'status' in update_data and update_data['status'] != old_status:
            TaskLogService.log_status_change(task, old_status, update_data['status'], user_id)
        info_changes = {
            field: {"old": old_info_values[field], "new": getattr(task, field)}
            for field in info_fields
            if field in update_data and old_info_values[field] != getattr(task, field)
        }
        TaskLogService.log_info_change(task, info_changes, user_id)

        return task
    
    @staticmethod
    def _get_tasks_filtered(filters):
        """
        通用分页查询引擎
        filters: dict，包含 team_id, assignee_id, user_id(creator) 等过滤条件

        自动剥离已解散团队的任务（幽灵数据过滤）。
        """
        from db.models import Team as TeamModel

        # 基础查询与预加载标签
        query = Task.query.options(joinedload(Task.tag_ref))

        # 归属权
        if 'team_id' in filters:
            if filters['team_id'] is None:
                query = query.filter(Task.team_id.is_(None)) # 个人任务
            else:
                query = query.filter(Task.team_id == filters['team_id']) # 特定团队任务
        else:
            # 全局视图：自动过滤已解散团队的任务
            query = query.outerjoin(
                TeamModel, TeamModel.id == Task.team_id
            ).filter(
                (Task.team_id.is_(None)) | (TeamModel.is_active == True)
            )

        if 'assignee_id' in filters:
            query = query.filter(Task.assignee_id == filters['assignee_id'])

        if 'membership_user_id' in filters:
            query = query.join(TeamMember, TeamMember.team_id == Task.team_id)
            query = query.filter(TeamMember.user_id == filters['membership_user_id'])
            
        if 'creator_id' in filters:
            query = query.filter(Task.user_id == filters['creator_id'])


        # 全景图: 只返回坐标计算需要的核心字段，减少网络传输负担
        view = filters['view']
        if view == 'compact':
            return [{
                "id": t.id,
                "p": t.priority, # 缩写键名进一步减小 JSON 体积
                "s": t.status,
                "d": t.deadline.isoformat() if t.deadline else None,
                "c": t.tag_ref.color if t.tag_ref else DEFAULT_TAG_COLOR,
            } for t in query.all()]
    
        # 标签筛选
        tag_id = filters['tag_id']
        if tag_id is not None:
            if tag_id == 0: # 约定 0 为无标签
                query = query.filter(Task.tag_id == None)
            else:
                query = query.filter_by(tag_id=tag_id)


        # 应用排序 
        sort_by = filters['sort_by']
        order = filters['order']
        
        # 处理特殊排序逻辑：优先级与状态映射
        if sort_by == 'priority':
            sort_field = case({ 'high': 3, 'medium': 2, 'low': 1 }, value=Task.priority)
        elif sort_by == 'status':
            sort_field = case({ 'in_progress': 3, 'pending': 2, 'done': 1 }, value=Task.status)
        elif sort_by == 'deadline': 
            sort_field = Task.deadline
        else:
            sort_field = Task.created_at

        if order == 'asc':
            query = query.order_by(nullslast(sort_field.asc()))
        else:
            query = query.order_by(nullslast(sort_field.desc()))

        page_attr = filters['page']
        size_attr = filters['per_page']
        if page_attr is None and size_attr is None: # 兼容旧版未分页逻辑
            tasks = query.order_by(Task.created_at.desc()).all()
            return [task.to_dict() for task in tasks]
        
        page = page_attr if page_attr is not None else DEFAULT_PAGE
        size = size_attr if size_attr is not None else DEFAULT_PAGE_SIZE

        total = query.count()
        tasks = query.offset((page - 1) * size).limit(size).all()
        pages = max(1, math.ceil(total / size))

        
        return {
            "items": [task.to_dict() for task in tasks],
            "total": total,
            "page": page,
            "size": size,
            "pages": pages
        }
    

    @staticmethod
    def get_tasks(user_id, args, is_personal, id_filters):
        """按权限范围查询任务，支持团队成员隔离、标签筛选、排序和分页。"""
        team_id = id_filters.get('team_id')
        if not is_personal:
            membership = get_user_role_in_team(user_id, team_id)
            if not membership:
                raise PermissionError("用户不在该团队中")

        tag_id = args.get('tag_id')
        if tag_id is not None:
            tag_id = TaskService._normalize_optional_int(tag_id, 'tag_id')
            TaskService._validate_tag_scope(tag_id, user_id=user_id, team_id=team_id)

        sort_by = args.get('sort_by', 'created_at')
        if sort_by not in ['created_at', 'priority', 'status', 'deadline']:
            raise ValueError("无效的排序字段")

        order = args.get('order', 'desc')
        if order not in ['asc', 'desc']:
            raise ValueError("无效的排序方向")

        page = args.get('page', type=int)
        per_page = args.get('size', type=int)
        if page is not None and page < 1:
            raise ValueError("页码必须大于等于 1")
        if per_page is not None and (per_page < 1 or per_page > 200):
            raise ValueError("每页数量必须在 1 到 200 之间")
        
        filters = {
            'tag_id': tag_id,
            'sort_by': sort_by,
            'order': order,
            'page': page,
            'per_page': per_page,
            'view': args.get('view'),
        }
        
        filters.update(id_filters)

        result = TaskService._get_tasks_filtered(filters)
        return result
    
    # ==================== 依赖管理方法 ====================

    @staticmethod
    def add_task_dependency(task_id, depends_on_id, user_id, route_team_id=None, is_personal=False):
        """添加前置依赖"""
        task = TaskService.get_task_by_id(task_id, user_id, is_personal, route_team_id)
        depends_on = TaskService.get_task_by_id(depends_on_id, user_id, is_personal, route_team_id)
        
        # 验证依赖范围
        if task.team_id is None and depends_on.team_id is not None:
            raise ValueError("个人任务不能依赖团队任务")
        if task.team_id is not None and depends_on.team_id != task.team_id:
            raise ValueError("团队任务只能依赖同一团队的任务")
        if task.team_id is None and depends_on.user_id != user_id:
            raise ValueError("个人任务只能依赖自己的其他任务")
        if task.id == depends_on.id:
            raise ValueError("任务不能依赖自身")
        
        # 检查循环依赖
        if TaskService._check_circular_dependency(task_id, depends_on_id):
            raise ValueError("添加此依赖将导致循环依赖")
        
        task.dependencies.append(depends_on)
        db.session.commit()
        return True

    @staticmethod
    def remove_task_dependency(task_id, depends_on_id, user_id, route_team_id=None, is_personal=False):
        """移除前置依赖"""
        task = TaskService.get_task_by_id(task_id, user_id, is_personal, route_team_id)
        depends_on = TaskService.get_task_by_id(depends_on_id, user_id, is_personal, route_team_id)
        
        if depends_on in task.dependencies:
            task.dependencies.remove(depends_on)
            db.session.commit()
        else:
            raise ValueError("依赖关系不存在")
        return True

    @staticmethod
    def _check_circular_dependency(task_id, depends_on_id):
        DependencyService.has_circular_dependency(task_id, depends_on_id)

    @staticmethod
    def can_complete_task(task_id, user_id, route_team_id=None, is_personal=False):
        """悲观锁校验：锁死当前任务及所有前置节点，穿透检查 DONE 条件。

        使用 SELECT FOR UPDATE 在同一事务内锁住涉及的所有行，
        防范 A 校验通过 → B 修改前置 → A 提交 DONE 的竞态窗口。
        """
        task = TaskService.get_task_by_id(task_id, user_id, is_personal, route_team_id)

        # 悲观锁：锁死当前任务记录
        locked_task = (
            Task.query
            .filter_by(id=task.id)
            .with_for_update()
            .first()
        )

        if locked_task is None:
            raise NotFoundError("任务不存在")

        # 收集所有前置任务 ID 并锁死
        predecessor_ids = [dep.id for dep in locked_task.dependencies.all()]

        locked_predecessors = []
        if predecessor_ids:
            locked_predecessors = (
                Task.query
                .filter(Task.id.in_(predecessor_ids))
                .with_for_update()
                .all()
            )

        # 穿透校验：所有前置任务必须为 DONE
        incomplete = [t for t in locked_predecessors if t.status != TaskStatus.DONE]
        if incomplete:
            titles = ", ".join(f"#{t.id} {t.title}" for t in incomplete)
            raise BusinessRuleError(
                f"存在未完成的前置任务，无法将当前任务切为完成状态: {titles}"
            )

        return True, "可以完成"

    @staticmethod
    def _lock_and_verify_done(task):
        """悲观锁校验：锁死当前任务及所有前置节点，验证 DONE 条件。

        此方法与 update_task 在同一 db.session 事务内执行，
        SELECT FOR UPDATE 锁持续到 commit/rollback 为止。
        """
        predecessor_ids = [dep.id for dep in task.dependencies.all()]
        if not predecessor_ids:
            return

        locked = (
            Task.query
            .filter(Task.id.in_(predecessor_ids))
            .with_for_update()
            .all()
        )

        incomplete = [t for t in locked if t.status != TaskStatus.DONE]
        if incomplete:
            titles = ", ".join(f"#{t.id} {t.title}" for t in incomplete)
            raise BusinessRuleError(
                f"存在未完成的前置任务，无法将当前任务切为完成状态: {titles}"
            )

    # ==================== 删除任务处理 ====================

    @staticmethod
    def _get_or_create_special_tag(user_id, team_id, tag_name, tag_color="#9e9e9e"):
        """获取或创建特殊标签"""
        if team_id:
            tag = Tag.query.filter_by(team_id=team_id, name=tag_name).first()
        else:
            tag = Tag.query.filter_by(user_id=user_id, name=tag_name).first()
        
        if not tag:
            tag = Tag(name=tag_name, color=tag_color, user_id=user_id if not team_id else None, team_id=team_id if team_id else None)
            db.session.add(tag)
            db.session.flush()
        return tag

    @staticmethod
    def delete_task_with_dependencies(task_id, user_id, is_personal=False, route_team_id=None):
        """限制删除策略：有后继则阻断，无后继则安全断开前置并删除。

        规则：
        1. 出度 > 0（被后继依赖）→ 严格禁止删除，抛出 BusinessRuleError
        2. 无后继 → 清理 task_dependencies 前置关联 → 物理删除任务
        3. 写入审计日志以供追溯
        """
        task = TaskService.get_task_by_id(task_id, user_id, is_personal, route_team_id)

        # 权限检查
        if task.team_id:
            role = get_user_role_in_team(user_id, task.team_id)
            if role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
                raise PermissionError("只有团队拥有者或管理员可以删除任务")
        else:
            if task.user_id != user_id:
                raise PermissionError("无权删除他人的个人任务")

        # 检查出度：存在后继依赖则阻断
        successors = DependencyService.get_successors(task_id)
        if successors:
            raise BusinessRuleError(
                "该任务仍被其他后继任务依赖，无法直接删除，请先在后继任务中解绑依赖链"
            )

        # 清理前置依赖关联行
        predecessors = task.dependencies.all()
        if predecessors:
            for pred in predecessors:
                task.dependencies.remove(pred)

        logger.warning(
            "AUDIT_LOG: Task [%s] '%s' deleted (user=%s, team=%s). "
            "Predecessors detached: %s. "
            "Check for potential orphan semantic paths.",
            task.id, task.title, user_id, task.team_id,
            [p.id for p in predecessors],
        )

        db.session.delete(task)
        db.session.commit()
        return {"deleted_task_id": task.id, "detached_predecessors": [p.id for p in predecessors]}

    # ==================== 成员离开处理 ====================

    @staticmethod
    def handle_member_leave_team(team_id, user_id, is_owner_leaving=False):
        """成员离队状态解耦：
        - 已完成 (DONE) 任务保留原 assignee_id 供审计。
        - 未完成 (PENDING/IN_PROGRESS) 任务 assignee_id 置 NULL 退回公海池。
        - 仅 Owner 可调用 is_owner_leaving=True（需先转让或解散）。
        """
        team = db.session.get(Team, team_id)
        if not team:
            raise NotFoundError("团队不存在")

        # Owner 逃逸硬限制
        if not is_owner_leaving and team.owner_id == user_id:
            raise BusinessRuleError(
                "团队 Owner 不能直接离队，请先转让所有权或解散团队"
            )

        # 未完成任务：置空 assignee，退回公海池
        unfinished = Task.query.filter(
            Task.team_id == team_id,
            Task.assignee_id == user_id,
            Task.status != 'done'
        ).all()

        unassigned_ids = []
        for task in unfinished:
            task.assignee_id = None
            task.pending_reassign = True
            unassigned_ids.append(task.id)

        return {
            'unassigned_count': len(unassigned_ids),
            'unassigned_task_ids': unassigned_ids,
        }

    # ==================== 团队解散处理 ====================

    @staticmethod
    def handle_team_dissolution(team_id, owner_id):
        """团队解散：任务转为个人任务"""
        team_tasks = Task.query.filter_by(team_id=team_id).all()
        dissolved_tag = TaskService._get_or_create_special_tag(owner_id, None, '解散团队任务', "#795548")
        
        converted = []
        for task in team_tasks:
            task.team_id = None
            task.assignee_id = None
            task.tag_id = dissolved_tag.id
            converted.append(task.id)

        return {'converted_tasks': converted, 'count': len(converted)}
