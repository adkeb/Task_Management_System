from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import db
from db.models import Tag, Task
from utils.constants import HTTP_OK, HTTP_CREATED, HTTP_BAD_REQUEST, HTTP_NOT_FOUND, DEFAULT_TAG_COLOR, HTTP_CONFLICT, MAX_TAGS

tags_bp = Blueprint('tags', __name__)

@tags_bp.route('', methods=['GET'])
@jwt_required()
def get_tags():
    user_id = get_jwt_identity()
    user_tags = Tag.query.filter_by(user_id=user_id).all()
    return jsonify([tag.to_dict() for tag in user_tags]), HTTP_OK

@tags_bp.route('', methods=['POST'])
@jwt_required()
def create_tag():
    user_id = get_jwt_identity()
    current_count = Tag.query.filter_by(user_id=user_id).count()
    if current_count >= MAX_TAGS:
        return jsonify({'error': f'每个用户最多创建 {MAX_TAGS} 个标签'}), HTTP_BAD_REQUEST
    
    data = request.get_json()
    name = data.get('name', '').strip()
    color = data.get('color', DEFAULT_TAG_COLOR)

    if not name:
        return jsonify({'error': '标签名称不能为空'}), HTTP_BAD_REQUEST

    # 校验同名
    if Tag.query.filter_by(user_id=user_id, name=name).first():
        return jsonify({'error': '该标签名称已存在'}), HTTP_CONFLICT

    new_tag = Tag(name=name, color=color, user_id=user_id)
    db.session.add(new_tag)
    db.session.commit()
    return jsonify(new_tag.to_dict()), HTTP_CREATED


@tags_bp.route('/<int:tag_id>', methods=['PUT'])
@jwt_required()
def update_tag(tag_id):
    user_id = get_jwt_identity()
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    
    if not tag:
        return jsonify({'error': '标签不存在'}), HTTP_NOT_FOUND

    data = request.get_json()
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
    user_id = get_jwt_identity()
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    
    if not tag:
        return jsonify({'error': '标签不存在'}), HTTP_NOT_FOUND

    db.session.delete(tag)
    db.session.commit()
    return jsonify({'message': '标签已删除，相关任务已归类为无标签'}), HTTP_OK