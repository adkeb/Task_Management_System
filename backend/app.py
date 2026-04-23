from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from db import db

# 导入所有业务蓝图
from api.auth import auth_bp
from api.tasks import tasks_bp
from api.users import users_bp
from api.tags import tags_bp
from api.teams_tasks import teams_tasks_bp  
from utils.constants import HTTP_OK, HTTP_NOT_FOUND, HTTP_METHOD_NOT_ALLOWED, HTTP_SERVER_ERROR

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 1. 初始化扩展
    CORS(app, supports_credentials=True)
    jwt = JWTManager(app)
    db.init_app(app)

    # 2. 注册蓝图 (Blueprint)
    # 统一加上 /api 前缀，方便前端调用
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(tags_bp, url_prefix='/api/tags')
    app.register_blueprint(teams_tasks_bp, url_prefix='/api/teams')

    # 3. 注册全局错误处理 (从 app-ori 迁移并保持简洁)
    register_error_handlers(app)

    @app.route('/api/health', methods=['GET'])
    def health():
        return jsonify({'status': 'healthy', 'version': '1.1.0'}), HTTP_OK

    return app

def register_error_handlers(app):
    """统一管理异常响应"""
    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({'error': '接口不存在'}), HTTP_NOT_FOUND

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return jsonify({'error': '请求方法不允许'}), HTTP_METHOD_NOT_ALLOWED

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # 生产环境下可以记录日志，但返回给前端简洁的 500
        return jsonify({'error': '服务器内部错误', 'details': str(error)}), HTTP_SERVER_ERROR

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)