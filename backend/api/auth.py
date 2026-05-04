from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, 
    jwt_required, 
    get_jwt_identity,
    set_access_cookies,
    unset_jwt_cookies
)
from db import db
from db.models import User
from utils.validators import validate_username, validate_password
from utils.login_limiter import limiter
from utils.constants import (
    HTTP_OK,
    HTTP_CREATED,
    HTTP_BAD_REQUEST,
    HTTP_UNAUTHORIZED,
    HTTP_NOT_FOUND,
    HTTP_CONFLICT,
    HTTP_TOO_MANY_REQUESTS,
)

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), HTTP_BAD_REQUEST

    if not validate_username(username):
        return jsonify({'error': '用户名必须为4-20位字母、数字或下划线'}), HTTP_BAD_REQUEST

    if not validate_password(password):
        return jsonify({'error': '密码长度至少6位，且必须同时包含字母和数字'}), HTTP_BAD_REQUEST

    if User.query.filter_by(username=username).first():
        return jsonify({'error': '用户名已存在'}), HTTP_CONFLICT

    user = User(username=username, 
                nickname=f"{username}的昵称", # 昵称初始化为用户名
)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    # 注册后自动登录，并设置 cookie
    access_token = create_access_token(identity=str(user.id))
    response = jsonify({
        'message': '注册成功',
        'username': user.username,
        'user_id': user.id
    })
    set_access_cookies(response, access_token)
    return response, HTTP_CREATED

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), HTTP_BAD_REQUEST

    # 检查登录限制
    allowed, reason, remaining_time = limiter.is_allowed(username)
    if not allowed:
        return jsonify({
            'error': f'{reason}，请在{remaining_time}秒后重试',
            'lockout': True,
            'remaining_time': remaining_time
        }), HTTP_TOO_MANY_REQUESTS

    # 检查用户名和密码
    user = User.query.filter_by(username=username).first()

    if not user or not user.check_password(password):
        # 记录失败登录尝试
        username_banned = limiter.record_failure(username)
        username_attempts = limiter.get_remaining_attempts(username)

        error_message = '用户名或密码错误'

        # 如果剩余尝试次数少于最大值，则添加警告信息
        if username_attempts < limiter.USERNAME_MAX_ATTEMPTS:
            error_message += f'，剩余尝试次数: {username_attempts}'

        return jsonify({'error': error_message}), HTTP_UNAUTHORIZED

    # 记录成功登录
    limiter.record_success(username)

    # 创建访问令牌
    access_token = create_access_token(identity=str(user.id))
    response = jsonify({'message': '登录成功', 'user_id': user.id, 'username': user.username})
    set_access_cookies(response, access_token)
    return response, HTTP_OK

@auth_bp.route('/logout', methods=['POST'])
def logout():
    response = jsonify({'message': '登出成功'})
    unset_jwt_cookies(response)
    return response, HTTP_OK

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user:
        return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND
    return jsonify({'id': user.id, 'username': user.username})
