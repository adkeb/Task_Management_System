from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, or_
# 冗余代码：排序表达式和预加载逻辑已经下沉到 TaskService，此处不再直接使用。
# from sqlalchemy import case, nullslast
# from sqlalchemy.orm import joinedload
from services.task_service import TaskService
from utils.exceptions import NotFoundError, BusinessRuleError
from datetime import datetime, timezone
from db import db
from db.models import Task
from db.models import Tag
from services.task_log_service import TaskLogService
# 冗余代码：分页计算已经由 TaskService 负责。
# import math
from utils.constants import (
    HTTP_OK,
    HTTP_BAD_REQUEST,
    HTTP_NOT_FOUND,
    HTTP_CREATED,
    HTTP_FORBIDDEN,
)
# 冗余代码：默认分页和默认标签颜色由 TaskService/模型层使用，API 层不再使用。
# from utils.constants import DEFAULT_PAGE, DEFAULT_PAGE_SIZE, DEFAULT_TAG_COLOR

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('', methods=['POST'])
@jwt_required()
def create_task():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    if data.get('team_id') is not None:
        return jsonify({'error': '此接口仅用于创建个人任务，不能包含 team_id'}), HTTP_FORBIDDEN
    
    try:
        # 调用 Service，内部会处理权限校验
        new_task = TaskService.create_task(user_id, data)
        return jsonify(new_task.to_dict()), HTTP_CREATED
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@tasks_bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=True)
        if task.team_id is not None:
            return jsonify({'error': '请通过团队空间接口访问此任务'}), HTTP_FORBIDDEN
        return jsonify(task.to_dict()), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND

@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    
    if data.get('team_id') is not None:
        return jsonify({'error': '不可通过此接口将个人任务转移至团队'}), HTTP_BAD_REQUEST
    
    try:
        # 检查状态变更
        if data.get('status') == 'done':
            can_complete, message = TaskService.can_complete_task(task_id, user_id, is_personal=True)
            if not can_complete:
                return jsonify({'error': message}), HTTP_BAD_REQUEST

        updated_task = TaskService.update_task(task_id, user_id, data, is_personal=True)
        return jsonify(updated_task.to_dict()), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    except BusinessRuleError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    user_id = int(get_jwt_identity())
    
    try:
        result = TaskService.delete_task_with_dependencies(task_id, user_id, is_personal=True)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@tasks_bp.route('', methods=['GET'])
@jwt_required()
def get_tasks():
    user_id = int(get_jwt_identity())

    id_filters = {
        'creator_id': user_id,
        'team_id': None,
    }

    try:
        result = TaskService.get_tasks(user_id, request.args, True, id_filters)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST


@tasks_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_task_stats():
    user_id = int(get_jwt_identity())
    now = datetime.now(timezone.utc)

    # 属于用户的任务过滤条件
    # 条件1：用户创建的且没有归属团队的任务（个人任务）
    # 条件2：分配给用户的团队任务
    my_tasks_filter = or_(
        (Task.user_id == user_id) & (Task.team_id == None),
        (Task.assignee_id == user_id)
    )
    # 状态统计
    status_stats = db.session.query(
        Task.status, func.count(Task.id)
    ).filter(my_tasks_filter).group_by(Task.status).all()

    # 优先级统计
    priority_stats = db.session.query(
        Task.priority, func.count(Task.id)
    ).filter(my_tasks_filter).group_by(Task.priority).all()

    # 标签统计
    tag_stats = db.session.query(
        Tag.name, func.count(Task.id)
    ).join(Task, Tag.id == Task.tag_id)\
     .filter(my_tasks_filter).group_by(Tag.name).all()

    # 过期任务统计 (未完成且 DDL 已过)
    overdue_count = Task.query.filter(
        my_tasks_filter,
        Task.status != 'done',
        Task.deadline < now
    ).count()

    return jsonify({
        "status": dict(status_stats),
        "priority": dict(priority_stats),
        "tags": dict(tag_stats),
        "overdue": overdue_count,
        "total": Task.query.filter(my_tasks_filter).count()
    }), HTTP_OK

@tasks_bp.route('/<int:task_id>/dependencies', methods=['GET'])
@jwt_required()
def get_task_dependencies(task_id):
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=True)
        from services.dependency_service import DependencyService
        return jsonify(DependencyService.serialize_dependency_tree(task)), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND

@tasks_bp.route('/<int:task_id>/dependencies/<int:depends_on_id>', methods=['POST'])
@jwt_required()
def add_dependency(task_id, depends_on_id):
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=True)
        dep = TaskService.get_task_by_id(depends_on_id, user_id, is_personal=True)
        from services.dependency_service import DependencyService
        DependencyService.validate_dependency_scope(task, dep)
        DependencyService.has_circular_dependency(task.id, dep.id)
        task.dependencies.append(dep)
        db.session.commit()
        TaskLogService.log_dependency_change(task, dep, "ADD", user_id)
        return jsonify({'message': '依赖关系添加成功'}), HTTP_OK
    except (PermissionError, ValueError, BusinessRuleError) as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@tasks_bp.route('/<int:task_id>/dependencies/<int:depends_on_id>', methods=['DELETE'])
@jwt_required()
def remove_dependency(task_id, depends_on_id):
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=True)
        dep = TaskService.get_task_by_id(depends_on_id, user_id, is_personal=True)
        task.dependencies.remove(dep)
        db.session.commit()
        TaskLogService.log_dependency_change(task, dep, "REMOVE", user_id)
        return jsonify({'message': '依赖关系删除成功'}), HTTP_OK
    except (PermissionError, ValueError) as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND

@tasks_bp.route('/dependencies/circular-check', methods=['POST'])
@jwt_required()
def check_circular():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    try:
        task = TaskService.get_task_by_id(data['task_id'], user_id, is_personal=True)
        dep = TaskService.get_task_by_id(data['depends_on_id'], user_id, is_personal=True)
        from services.dependency_service import DependencyService
        DependencyService.validate_dependency_scope(task, dep)
        DependencyService.has_circular_dependency(task.id, dep.id)
        return jsonify({'has_circular': False}), HTTP_OK
    except Exception as e:
        return jsonify({'has_circular': True, 'reason': str(e)}), HTTP_OK

@tasks_bp.route('/<int:task_id>/logs', methods=['GET'])
@jwt_required()
def get_task_logs(task_id):
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, is_personal=True)
        from services.task_log_service import TaskLogService
        logs = TaskLogService.get_logs(task_id)
        return jsonify([log.to_dict() for log in logs]), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
