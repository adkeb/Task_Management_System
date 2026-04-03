from db.database import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sqlalchemy import event
from .test_data import INITIAL_TAGS
from utils.constants import DEFAULT_TAG_NAME, DEFAULT_TAG_COLOR

class User(db.Model):
    """用户模型 - 存储用户账户信息"""
    __tablename__ = 'users'  # 数据库表名
    
    # 字段定义
    id = db.Column(db.Integer, primary_key=True)  # 主键，自动递增
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    nickname = db.Column(db.String(80), nullable=False, default='用户')
    bio = db.Column(db.String(200), nullable=True)  # 个人简介
    avatar_url = db.Column(db.Text, default='/default-avatar.jpg')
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
    # 删除标签时，任务的tag_id设置为NULL，即无标签
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id', ondelete='SET NULL'))
    tag_ref = db.relationship('Tag', backref='associated_tasks')

    
    def to_dict(self):
        """序列化为字典"""
        now = datetime.utcnow()
        # 如果有截止日期，且未完成，且当前时间已过截止日期，则判定为过期
        is_overdue = self.deadline is not None and self.status != 'done' and self.deadline < now
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'tag_id': self.tag_id,
            'tag': self.tag_ref.to_dict() if self.tag_ref else {
                "id": None, 
                "name": DEFAULT_TAG_NAME, 
                "color": DEFAULT_TAG_COLOR
            },
            'status': self.status,
            'priority': self.priority,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'user_id': self.user_id,
            'is_overdue': is_overdue,
        }


class Tag(db.Model):
    """标签模型 - 任务分类标签"""
    __tablename__ = 'tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(7), default=DEFAULT_TAG_COLOR) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # 同一个用户下标签名不能重复
    __table_args__ = (db.UniqueConstraint('user_id', 'name', name='_user_tag_uc'),)

    
    def to_dict(self):
        """序列化为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
        }
    

@event.listens_for(User, 'after_insert')
def provide_default_tags(mapper, connection, target):
    """
    当新的 User 插入数据库后，自动触发此函数
    """
    tag_table = Tag.__table__
    connection.execute(
        tag_table.insert(),
        [
            {
                "name": tag['name'], 
                "color": tag['color'], 
                "user_id": target.id
            } 
            for tag in INITIAL_TAGS
        ]
    )