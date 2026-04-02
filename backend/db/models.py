# backend/db/models.py
from db.database import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime


class User(db.Model):
    """用户模型 - 存储用户账户信息"""
    __tablename__ = 'users'  # 数据库表名
    
    # 字段定义
    id = db.Column(db.Integer, primary_key=True)  # 主键，自动递增
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    nickname = db.Column(db.String(80), nullable=False, default='用户')
    bio = db.Column(db.String(200), nullable=True)  # 个人简介
    avatar_url = db.Column(db.String(500), nullable=True)  # 头像URL
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系定义（一对多）
    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')
    tags = db.relationship('Tag', back_populates='user', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """设置密码哈希"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """序列化为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname,
            'bio': self.bio,
            'avatar_url': self.avatar_url,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Task(db.Model):
    """任务模型 - 存储任务信息"""
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, done
    priority = db.Column(db.String(10), default='medium')  # low, medium, high
    deadline = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 外键（实现用户分离的关键）
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id'), nullable=True, index=True)
    
    # 关系定义
    user = db.relationship('User', back_populates='tasks')
    tag = db.relationship('Tag', back_populates='tasks')
    
    def to_dict(self):
        """序列化为字典"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'user_id': self.user_id,
            'tag_id': self.tag_id,
            'tag': self.tag.to_dict() if self.tag else None
        }


class Tag(db.Model):
    """标签模型 - 任务分类标签"""
    __tablename__ = 'tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(7), default='#3B82F6')  # 颜色代码，如 #FF0000
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # 关系定义
    user = db.relationship('User', back_populates='tags')
    tasks = db.relationship('Task', back_populates='tag')
    
    def to_dict(self):
        """序列化为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'user_id': self.user_id
        }