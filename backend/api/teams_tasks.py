# api/teams.py (针对团队任务的部分)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.task_service import TaskService
from services.tag_service import TagService
from utils.exceptions import NotFoundError
from utils.constants import (
    HTTP_OK, HTTP_BAD_REQUEST, HTTP_NOT_FOUND, HTTP_CREATED, DEFAULT_TAG_COLOR, HTTP_FORBIDDEN
)

teams_tasks_bp = Blueprint('teams_tasks', __name__)

@teams_tasks_bp.route('/<int:team_id>/tasks', methods=['POST'])
@jwt_required()
def create_team_task(team_id):
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    
    # 将 URL 中的 team_id 注入 payload，统一由 Service 处理
    data['team_id'] = team_id

    try:
        new_task = TaskService.create_task(user_id, data)
        return jsonify(new_task.to_dict()), HTTP_CREATED
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@teams_tasks_bp.route('/<int:team_id>/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_team_task(team_id, task_id):
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    
    # 防御前端乱传 URL和Body 不一致的 team_id
    data['team_id'] = team_id 

    try:
        updated_task = TaskService.update_task(task_id, user_id, data, route_team_id=team_id)
        return jsonify(updated_task.to_dict()), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except NotFoundError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST

@teams_tasks_bp.route('/<int:team_id>/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_team_task(team_id, task_id):
    user_id = int(get_jwt_identity())
    try:
        TaskService.delete_task(task_id, user_id, route_team_id=team_id)
        return jsonify({'message': '删除成功'}), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND
    

@teams_tasks_bp.route('/<int:team_id>/tasks', methods=['GET'])
@jwt_required()
def get_team_tasks(team_id):
    user_id = int(get_jwt_identity())
    
    id_filters = {
        'team_id': team_id
    }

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
    
    id_filters = {
        'assignee_id': user_id # 跨团队查询不需要设置 team_id
    }
    
    try:
        result = TaskService.get_tasks(user_id, request.args, True, id_filters)
        return jsonify(result), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST




@teams_tasks_bp.route('/<int:team_id>/tags', methods=['GET'])
@jwt_required()
def get_team_tags(team_id):
    user_id = int(get_jwt_identity())
    try:
        tags = TagService.get_team_tags(team_id, user_id)
        return jsonify([t.to_dict() for t in tags]), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN