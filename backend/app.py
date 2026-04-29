from flask import Flask, jsonify, g, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, get_jwt_identity, verify_jwt_in_request
from config import Config
from db import db
from api.auth import auth_bp
from api.tasks import tasks_bp
from api.users import users_bp
from api.tags import tags_bp
from api.teams import teams_bp
from api.teams_tasks import teams_tasks_bp
from functools import wraps
from utils.constants import (
    HTTP_OK,
    HTTP_NOT_FOUND,
    HTTP_METHOD_NOT_ALLOWED,
    HTTP_SERVER_ERROR,
    HTTP_UNAUTHORIZED,
    HTTP_FORBIDDEN,
)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 初始化扩展
    CORS(app, supports_credentials=True, origins=app.config.get('CORS_ORIGINS', '*'))
    jwt = JWTManager(app)
    db.init_app(app)

    # 请求钩子：在每个请求前设置用户上下文
    @app.before_request
    def before_request():
        g.current_user_id = None
        g.current_user = None
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            try:
                verify_jwt_in_request()
                user_id = get_jwt_identity()
                if user_id:
                    g.current_user_id = user_id
                    from db.models import User
                    g.current_user = db.session.get(User, int(user_id))
            except Exception:
                pass

    # 自定义装饰器：需要用户认证的端点
    def login_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not g.current_user_id:
                return jsonify({
                    'error': '未授权访问',
                    'message': '请先登录'
                }), HTTP_UNAUTHORIZED
            return f(*args, **kwargs)
        return decorated_function

    # 自定义装饰器：检查资源所有权
    def resource_owner(resource_model, resource_id_param='id'):
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not g.current_user_id:
                    return jsonify({'error': '未授权访问'}), HTTP_UNAUTHORIZED
                resource_id = kwargs.get(resource_id_param)
                if not resource_id:
                    return jsonify({'error': '资源ID缺失'}), HTTP_UNAUTHORIZED
                resource = db.session.get(resource_model, resource_id)
                if not resource:
                    return jsonify({'error': '资源不存在'}), HTTP_NOT_FOUND
                if hasattr(resource, 'user_id') and resource.user_id != g.current_user_id:
                    return jsonify({
                        'error': '无权访问此资源',
                        'message': '您不是该资源的拥有者'
                    }), HTTP_FORBIDDEN
                kwargs['resource'] = resource
                return f(*args, **kwargs)
            return decorated_function
        return decorator

    # JWT 错误处理
    @jwt.unauthorized_loader
    def unauthorized_response(callback):
        return jsonify({
            'error': '未授权访问',
            'message': '缺少认证令牌，请先登录'
        }), HTTP_UNAUTHORIZED

    @jwt.invalid_token_loader
    def invalid_token_response(error):
        return jsonify({
            'error': '无效的认证令牌',
            'message': '令牌无效或已损坏，请重新登录'
        }), HTTP_UNAUTHORIZED

    @jwt.expired_token_loader
    def expired_token_response(jwt_header, jwt_payload):
        return jsonify({
            'error': '令牌已过期',
            'message': '登录已过期，请重新登录'
        }), HTTP_UNAUTHORIZED

    @jwt.revoked_token_loader
    def revoked_token_response(jwt_header, jwt_payload):
        return jsonify({
            'error': '令牌已被撤销',
            'message': '该令牌已被撤销，请重新登录'
        }), HTTP_UNAUTHORIZED

    @jwt.user_identity_loader
    def user_identity_lookup(user):
        if isinstance(user, int):
            return user
        if hasattr(user, 'id'):
            return user.id
        return user

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data["sub"]
        from db.models import User
        return db.session.get(User, int(identity))

    # 注册蓝图
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(tags_bp, url_prefix='/api/tags')
    app.register_blueprint(teams_bp)  # teams_bp already has url_prefix='/api/teams'
    app.register_blueprint(teams_tasks_bp, url_prefix='/api/teams')

    # 健康检查接口
    @app.route('/api/health', methods=['GET'])
    def health():
        return jsonify({
            'status': 'ok',
            'message': '服务运行正常',
            'user_context': g.current_user_id is not None
        }), HTTP_OK

    # 当前用户信息接口
    @app.route('/api/current-user', methods=['GET'])
    @login_required
    def current_user():
        from db.models import User
        user = db.session.get(User, int(g.current_user_id))
        if not user:
            return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND
        return jsonify(user.to_dict()), HTTP_OK

    # 全局错误处理
    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({'error': '接口不存在'}), HTTP_NOT_FOUND

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return jsonify({'error': '请求方法不允许'}), HTTP_METHOD_NOT_ALLOWED

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception('Unhandled server error: %s', error)
        return jsonify({
            'error': '服务器内部错误',
            'message': '服务器发生异常，请稍后重试'
        }), HTTP_SERVER_ERROR

    # 请求日志
    @app.after_request
    def after_request(response):
        if app.config.get('DEBUG'):
            app.logger.info(
                f'{request.method} {request.path} - '
                f'User: {g.current_user_id} - '
                f'Status: {response.status_code}'
            )
        return response

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
