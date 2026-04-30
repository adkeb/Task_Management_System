from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import db
from db.models import User
from utils.constants import (
    HTTP_OK,
    HTTP_BAD_REQUEST,
    HTTP_NOT_FOUND,
    HTTP_FORBIDDEN,
    BIO_MAX_LENGTH,
    NICKNAME_MAX_LENGTH,
)
from utils.validators import validate_password

users_bp = Blueprint('users', __name__)

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user:
        return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND
    
    return jsonify(user.to_dict()), HTTP_OK

@users_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    
    if not user:
        return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND

    data = request.get_json() or {}

    # 更新昵称 (限制20字)
    if 'nickname' in data:
        nickname = data['nickname'].strip()
        if len(nickname) > NICKNAME_MAX_LENGTH:
            return jsonify({'error': f'昵称长度不能超过{NICKNAME_MAX_LENGTH}个字符'}), HTTP_BAD_REQUEST
        user.nickname = nickname

    # 更新个人简介 (限制200字)
    if 'bio' in data:
        bio = data['bio'].strip()
        if len(bio) > BIO_MAX_LENGTH:
            return jsonify({'error': f'个人简介长度不能超过{BIO_MAX_LENGTH}个字符'}), HTTP_BAD_REQUEST
        user.bio = bio

    # 更新头像 URL
    if 'avatar_url' in data:
        user.avatar_url = data['avatar_url']

    db.session.commit()
    
    return jsonify({
        'message': '个人资料更新成功',
        'user': user.to_dict()
    }), HTTP_OK

@users_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user:
        return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND
    
    data = request.get_json() or {}
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password') # 确认新密码

    # 基础非空校验
    if not all([old_password, new_password, confirm_password]):
        return jsonify({'error': '所有项均为必填'}), HTTP_BAD_REQUEST

    # 校验新密码与确认密码是否一致
    if new_password != confirm_password:
        return jsonify({'error': '两次输入的新密码不一致'}), HTTP_BAD_REQUEST

    # 校验旧密码是否正确
    if not user.check_password(old_password):
        return jsonify({'error': '旧密码错误'}), HTTP_FORBIDDEN

    # 新密码合法性校验
    if not validate_password(new_password):
        return jsonify({'error': '密码长度至少6位，且必须同时包含字母和数字'}), HTTP_BAD_REQUEST

    # 更新密码
    user.set_password(new_password)
    db.session.commit()

    return jsonify({'message': '密码修改成功，请牢记新密码'}), HTTP_OK
