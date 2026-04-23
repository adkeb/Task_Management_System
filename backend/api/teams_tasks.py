# api/teams.py (针对团队任务的部分)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.task_service import TaskService
from utils.exceptions import NotFoundError
from utils.constants import (
    HTTP_OK, HTTP_BAD_REQUEST, HTTP_NOT_FOUND, HTTP_CREATED, DEFAULT_TAG_COLOR, HTTP_FORBIDDEN
)

teams_bp = Blueprint('teams', __name__)

@teams_bp.route('/<int:team_id>/tasks', methods=['POST'])
@jwt_required()
def create_team_task(team_id):
    user_id = get_jwt_identity()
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

@teams_bp.route('/<int:team_id>/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_team_task(team_id, task_id):
    user_id = get_jwt_identity()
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

@teams_bp.route('/<int:team_id>/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_team_task(team_id, task_id):
    user_id = get_jwt_identity()
    try:
        TaskService.delete_task(task_id, user_id, route_team_id=team_id)
        return jsonify({'message': '删除成功'}), HTTP_OK
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_NOT_FOUND