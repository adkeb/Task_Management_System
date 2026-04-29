from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import db
from db.models import Tag
# 冗余代码：Tag 接口不再直接查询 Task，任务与标签关系交给数据库外键处理。
# from db.models import Task
from services.tag_service import TagService
from utils.constants import HTTP_OK, HTTP_CREATED, HTTP_BAD_REQUEST, HTTP_NOT_FOUND, HTTP_FORBIDDEN
# 冗余代码：当前标签接口没有使用 409 冲突码，重名仍按 400 返回。
# from utils.constants import HTTP_CONFLICT

tags_bp = Blueprint('tags', __name__)

@tags_bp.route('', methods=['GET'])
@jwt_required()
def get_personal_tags():
    user_id = int(get_jwt_identity())
    tags = TagService.get_personal_tags(user_id)
    return jsonify([t.to_dict() for t in tags]), HTTP_OK

@tags_bp.route('', methods=['POST'])
@jwt_required()
def create_personal_tag():
    user_id = int(get_jwt_identity())
    try:
        tag = TagService.create_tag(user_id, request.get_json() or {})
        return jsonify(tag.to_dict()), HTTP_CREATED
    except PermissionError as e:
        return jsonify({'error': str(e)}), HTTP_FORBIDDEN
    except ValueError as e:
        return jsonify({'error': str(e)}), HTTP_BAD_REQUEST
@tags_bp.route('/<int:tag_id>', methods=['PUT'])
@jwt_required()
def update_tag(tag_id):
    user_id = int(get_jwt_identity())
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    
    if not tag:
        return jsonify({'error': '标签不存在'}), HTTP_NOT_FOUND

    data = request.get_json() or {}
    new_name = data.get('name', '').strip()
    new_color = data.get('color')

    if new_name and new_name != tag.name:
        # 检查修改后的名字是否与其他标签冲突
        if Tag.query.filter_by(user_id=user_id, name=new_name).first():
            return jsonify({'error': '新标签名称已冲突'}), HTTP_BAD_REQUEST
        tag.name = new_name
    
    if new_color:
        tag.color = new_color

    db.session.commit()
    return jsonify(tag.to_dict()), HTTP_OK

@tags_bp.route('/<int:tag_id>', methods=['DELETE'])
@jwt_required()
def delete_tag(tag_id):
    user_id = int(get_jwt_identity())
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    
    if not tag:
        return jsonify({'error': '标签不存在'}), HTTP_NOT_FOUND

    db.session.delete(tag)
    db.session.commit()
    return jsonify({'message': '标签已删除，相关任务已归类为无标签'}), HTTP_OK
