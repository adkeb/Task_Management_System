# api/teams.py (针对团队任务的部分)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.models import Team, TeamRole
from services.task_service import TaskService
from services.task_log_service import TaskLogService
from services.tag_service import TagService
from services.utils import get_user_role_in_team
from utils.exceptions import NotFoundError, BusinessRuleError
from db import db
from utils.constants import (
    HTTP_OK,
    HTTP_BAD_REQUEST,
    HTTP_NOT_FOUND,
    HTTP_CREATED,
    HTTP_FORBIDDEN,
)
# 冗余代码：团队任务 API 不直接设置默认标签颜色，展示默认值由模型层 to_dict 负责。
# from utils.constants import DEFAULT_TAG_COLOR

teams_tasks_bp = Blueprint('teams_tasks', __name__)


def _resolve_team(team_code):
    """通过 code 解析团队（自动拦截已解散团队 → 403）。"""
    team = Team.query.filter_by(code=team_code).first()
    if not team:
        return None, (jsonify({'error': 'Team not found'}), HTTP_NOT_FOUND)
    if not team.is_active:
        return None, (jsonify({'error': '团队已解散，无法访问'}), HTTP_FORBIDDEN)
    return team, None


@teams_tasks_bp.route('/<team_code>/tasks', methods=['POST'])
@jwt_required()
def create_team_task(team_code):
    team, error = _resolve_team(team_code)
    if error:
        return error

    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    data['team_id'] = team.id

    try:
        new_task = TaskService.create_task(user_id, data)
        return jsonify(new_task.to_dict()), HTTP_CREATED
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST


@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_team_task(team_code, task_id):
    team, error = _resolve_team(team_code)
    if error:
        return error
    
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    
    data['team_id'] = team.id
    try:
        # 检查状态变更
        if data.get('status') == 'done':
            can_complete, message = TaskService.can_complete_task(task_id, user_id, route_team_id=team.id)
            if not can_complete:
                return jsonify({'error': message}), HTTP_BAD_REQUEST

        updated_task = TaskService.update_task(task_id, user_id, data, route_team_id=team.id)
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

@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_team_task(team_code, task_id):
    team, error = _resolve_team(team_code)
    if error:
        return error
    
    user_id = int(get_jwt_identity())
    
    try:
        result = TaskService.delete_task_with_dependencies(task_id, user_id, route_team_id=team.id)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@teams_tasks_bp.route('/<team_code>/tasks', methods=['GET'])
@jwt_required()
def get_team_tasks(team_code):
    team, error = _resolve_team(team_code)
    if error:
        return error

    user_id = int(get_jwt_identity())

    id_filters = {'team_id': team.id}

    try:
        result = TaskService.get_tasks(user_id, request.args, False, id_filters)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST


@teams_tasks_bp.route('/tasks/assigned', methods=['GET'])
@jwt_required()
def get_assigned_tasks():
    user_id = int(get_jwt_identity())

    id_filters = {'assignee_id': user_id, 'membership_user_id': user_id}

    try:
        result = TaskService.get_tasks(user_id, request.args, True, id_filters)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST


@teams_tasks_bp.route('/<team_code>/tags', methods=['GET'])
@jwt_required()
def get_team_tags(team_code):
    team, error = _resolve_team(team_code)
    if error:
        return error

    user_id = int(get_jwt_identity())
    try:
        tags = TagService.get_team_tags(team.id, user_id)
        return jsonify([t.to_dict() for t in tags]), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN

# 依赖管理接口
@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>/dependencies', methods=['GET'])
@jwt_required()
def get_team_task_dependencies(team_code, task_id):
    team, error = _resolve_team(team_code)
    if error:
        return error
    user_id = int(get_jwt_identity())
    try:
        task = TaskService.get_task_by_id(task_id, user_id, route_team_id=team.id)
        from services.dependency_service import DependencyService
        return jsonify(DependencyService.serialize_dependency_tree(task)), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND

@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>/dependencies/<int:depends_on_id>', methods=['POST'])
@jwt_required()
def add_team_task_dependency(team_code, task_id, depends_on_id):
    team, error = _resolve_team(team_code)
    if error:
        return error
    user_id = int(get_jwt_identity())
    role = get_user_role_in_team(user_id, team.id)
    if role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
        return jsonify({'error': '需要 Admin 或 Owner 权限'}), HTTP_FORBIDDEN
    try:
        task = TaskService.get_task_by_id(task_id, user_id, route_team_id=team.id)
        dep = TaskService.get_task_by_id(depends_on_id, user_id, route_team_id=team.id)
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

@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>/dependencies/<int:depends_on_id>', methods=['DELETE'])
@jwt_required()
def remove_team_task_dependency(team_code, task_id, depends_on_id):
    team, error = _resolve_team(team_code)
    if error:
        return error
    user_id = int(get_jwt_identity())
    role = get_user_role_in_team(user_id, team.id)
    if role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
        return jsonify({'error': '需要 Admin 或 Owner 权限'}), HTTP_FORBIDDEN
    try:
        task = TaskService.get_task_by_id(task_id, user_id, route_team_id=team.id)
        dep = TaskService.get_task_by_id(depends_on_id, user_id, route_team_id=team.id)
        task.dependencies.remove(dep)
        db.session.commit()
        TaskLogService.log_dependency_change(task, dep, "REMOVE", user_id)
        return jsonify({'message': '依赖关系删除成功'}), HTTP_OK
    except (PermissionError, ValueError) as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND

@teams_tasks_bp.route('/<team_code>/tasks/dependencies/circular-check', methods=['POST'])
@jwt_required()
def check_team_circular(team_code):
    team, error = _resolve_team(team_code)
    if error:
        return error
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    try:
        task = TaskService.get_task_by_id(data['task_id'], user_id, route_team_id=team.id)
        dep = TaskService.get_task_by_id(data['depends_on_id'], user_id, route_team_id=team.id)
        from services.dependency_service import DependencyService
        DependencyService.validate_dependency_scope(task, dep)
        DependencyService.has_circular_dependency(task.id, dep.id)
        return jsonify({'has_circular': False}), HTTP_OK
    except Exception as e:
        return jsonify({'has_circular': True, 'reason': str(e)}), HTTP_OK

@teams_tasks_bp.route('/<team_code>/tasks/<int:task_id>/logs', methods=['GET'])
@jwt_required()
def get_team_task_logs(team_code, task_id):
    team, error = _resolve_team(team_code)
    if error:
        return error

    user_id = int(get_jwt_identity())
    role = get_user_role_in_team(user_id, team.id)
    if not role:
        return jsonify({'error': '你当前不属于该团队，无权查看日志'}), HTTP_FORBIDDEN

    try:
        TaskService.get_task_by_id(task_id, user_id, route_team_id=team.id)
        from services.task_log_service import TaskLogService
        logs = TaskLogService.get_logs(task_id)
        return jsonify([log.to_dict() for log in logs]), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
