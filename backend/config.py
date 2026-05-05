import os
# 冗余代码：当前配置没有按主机名分支，socket 暂不需要。
# import socket
from datetime import timedelta

class Config:
    IS_DEVELOPMENT = True  # 默认假设为开发环境
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///tasks.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-dev-secret'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_TOKEN_LOCATION = ['cookies']
    JWT_COOKIE_SECURE = False  # 如果是 HTTPS 应该设为 True
    JWT_COOKIE_CSRF_PROTECT = False  # 如果启用 CSRF 保护需要额外处理，这里先简化
    JWT_ACCESS_COOKIE_NAME = 'access_token_cookie'
    JWT_HEADER_NAME = 'Authorization'
    JWT_HEADER_TYPE = 'Bearer'
    JSON_AS_ASCII = False

    # 数据库连接池配置
    SQLALCHEMY_POOL_SIZE = os.environ.get('SQLALCHEMY_POOL_SIZE', 10)
    SQLALCHEMY_MAX_OVERFLOW = os.environ.get('SQLALCHEMY_MAX_OVERFLOW', 20)
    SQLALCHEMY_POOL_TIMEOUT = os.environ.get('SQLALCHEMY_POOL_TIMEOUT', 30)
    SQLALCHEMY_POOL_RECYCLE = 3600  # 连接回收时间（秒）
    
    # CORS配置
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:5173,http://localhost:3000').split(',')
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
