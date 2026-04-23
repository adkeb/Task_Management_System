from flask import Flask, jsonify, g
from flask_cors import CORS
from flask_jwt_extended import JWTManager, get_jwt_identity, verify_jwt_in_request
from config import Config
from db import db
from api.auth import auth_bp
from backend.api.tasks import tasks_bp
from api.users import users_bp
from api.tags import tags_bp
from api.teams_tasks import teams_bp
from functools import wraps
from utils.constants import HTTP_UNAUTHORIZED, HTTP_FORBIDDEN, HTTP_SERVER_ERROR, HTTP_OK, HTTP_NOT_FOUND, HTTP_METHOD_NOT_ALLOWED


def create_app(config_class=Config):
    app = Flask(__name__)
    
    # 加载配置
    app.config.from_object(config_class)
    
    # 初始化扩展
    CORS(app, supports_credentials=True, origins=app.config.get('CORS_ORIGINS', '*'))
    jwt = JWTManager(app)
    db.init_app(app)
    
    # 请求钩子：在每个请求前设置用户上下文
    @app.before_request
    def before_request():
        """在请求处理前设置当前用户ID到全局对象g中"""
        g.current_user_id = None
        g.current_user = None
        
        # 尝试从JWT中获取用户身份
        # 注意：有些路由不需要认证（如注册、登录），所以这里不强制验证
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            try:
                # 验证JWT并获取用户ID
                verify_jwt_in_request()
                user_id = get_jwt_identity()
                if user_id:
                    g.current_user_id = user_id
                    # 可选：加载用户对象到g中，避免重复查询
                    from db.models import User
                    g.current_user = User.query.get(user_id)
            except Exception:
                # JWT无效或过期，不设置用户上下文
                pass
    
    # 自定义装饰器：需要用户认证的端点
    def login_required(f):
        """自定义认证装饰器，提供更清晰的错误信息"""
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
        """
        资源所有权验证装饰器
        用法: @resource_owner(Task, 'task_id')
        """
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not g.current_user_id:
                    return jsonify({'error': '未授权访问'}), HTTP_UNAUTHORIZED
                
                # 获取资源ID
                resource_id = kwargs.get(resource_id_param)
                if not resource_id:
                    return jsonify({'error': '资源ID缺失'}), HTTP_BAD_REQUEST
                
                # 查询资源
                resource = resource_model.query.get(resource_id)
                if not resource:
                    return jsonify({'error': '资源不存在'}), HTTP_NOT_FOUND
                
                # 检查所有权（假设资源有user_id字段）
                if hasattr(resource, 'user_id') and resource.user_id != g.current_user_id:
                    return jsonify({
                        'error': '无权访问此资源',
                        'message': '您不是该资源的拥有者'
                    }), HTTP_FORBIDDEN
                
                # 将资源对象传递给视图函数
                kwargs['resource'] = resource
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    # JWT 错误处理
    @jwt.unauthorized_loader
    def unauthorized_response(callback):
        """处理缺少JWT token的情况"""
        return jsonify({
            'error': '未授权访问',
            'message': '缺少认证令牌，请先登录'
        }), HTTP_UNAUTHORIZED
    
    @jwt.invalid_token_loader
    def invalid_token_response(error):
        """处理无效JWT token的情况"""
        return jsonify({
            'error': '无效的认证令牌',
            'message': '令牌无效或已损坏，请重新登录'
        }), HTTP_UNAUTHORIZED
    
    @jwt.expired_token_loader
    def expired_token_response(jwt_header, jwt_payload):
        """处理过期JWT token的情况"""
        return jsonify({
            'error': '令牌已过期',
            'message': '登录已过期，请重新登录'
        }), HTTP_UNAUTHORIZED
    
    @jwt.revoked_token_loader
    def revoked_token_response(jwt_header, jwt_payload):
        """处理已被撤销的JWT token"""
        return jsonify({
            'error': '令牌已被撤销',
            'message': '该令牌已被撤销，请重新登录'
        }), HTTP_UNAUTHORIZED
    
    @jwt.user_identity_loader
    def user_identity_lookup(user):
        """自定义用户身份加载器"""
        # 如果user是整数（用户ID），直接返回
        if isinstance(user, int):
            return user
        # 如果user是User对象，返回其ID
        if hasattr(user, 'id'):
            return user.id
        return user
    
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        """JWT回调：根据用户ID加载用户对象"""
        identity = jwt_data["sub"]
        from db.models import User
        return User.query.get(identity)
    
    # 注册蓝图
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(tags_bp, url_prefix='/api/tags')
    app.register_blueprint(teams_bp, url_prefix='/api/teams')
    
    # 健康检查接口
    @app.route('/api/health', methods=['GET'])
    def health():
        """健康检查接口"""
        return jsonify({
            'status': 'ok',
            'message': '服务运行正常',
            'user_context': g.current_user_id is not None
        }), HTTP_OK
    
    # 当前用户信息接口
    @app.route('/api/current-user', methods=['GET'])
    @login_required
    def current_user():
        """获取当前登录用户信息"""
        from db.models import User
        user = User.query.get(g.current_user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), HTTP_NOT_FOUND
        return jsonify(user.to_dict()), HTTP_OK
    
    # 全局错误处理
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': '接口不存在',
            'message': '请求的资源未找到'
        }), HTTP_NOT_FOUND
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f'服务器错误: {error}')
        return jsonify({
            'error': '服务器内部错误',
            'message': '请稍后重试'
        }), HTTP_SERVER_ERROR
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            'error': '方法不允许',
            'message': '请检查请求方法'
        }), HTTP_METHOD_NOT_ALLOWED
    
    # 数据库连接池配置（生产环境）
    @app.before_first_request
    def configure_database_pool():
        """配置数据库连接池（仅首次请求时执行）"""
        if app.config.get('SQLALCHEMY_POOL_SIZE'):
            from sqlalchemy.pool import QueuePool
            db.engine.pool = QueuePool(
                creator=db.engine.pool._creator,
                pool_size=app.config['SQLALCHEMY_POOL_SIZE'],
                max_overflow=app.config.get('SQLALCHEMY_MAX_OVERFLOW', 10),
                timeout=app.config.get('SQLALCHEMY_POOL_TIMEOUT', 30)
            )
    
    # 添加请求日志中间件（可选）
    @app.after_request
    def after_request(response):
        """请求完成后记录日志"""
        if app.config.get('DEBUG'):
            app.logger.info(
                f'{request.method} {request.path} - '
                f'User: {g.current_user_id} - '
                f'Status: {response.status_code}'
            )
        return response
    
    return app


if __name__ == '__main__':
    from flask import request
    app = create_app()
    
    # 获取配置的运行参数
    host = app.config.get('HOST', '0.0.0.0')
    port = app.config.get('PORT', 5000)
    debug = app.config.get('DEBUG', True)
    
    # 启动应用
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True  # 启用多线程处理请求
    )