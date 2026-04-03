from datetime import datetime
from sqlalchemy import event
from werkzeug.security import generate_password_hash, check_password_hash
from .database import db
from .test_data import INITIAL_TAGS
from utils.constants import DEFAULT_TAG_NAME, DEFAULT_TAG_COLOR

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    nickname = db.Column(db.String(20)) 
    # avatar_url = db.Column(db.String(255), default='/default-avatar.jpg') # 头像路径
    avatar_url = db.Column(db.Text, default='/default-avatar.jpg')
    bio = db.Column(db.String(200), default='用一句话介绍自己吧...') 
    tags = db.relationship('Tag', backref='owner', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname,
            'avatar_url': self.avatar_url,
            'bio': self.bio,
            'created_at': self.created_at.isoformat()
        }

    tasks = db.relationship('Task', backref='owner', lazy=True, cascade='all, delete-orphan')

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    priority = db.Column(db.String(10), default='medium')
    deadline = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # 删除标签时，任务的tag_id设置为NULL，即无标签
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id', ondelete='SET NULL'))
    tag_ref = db.relationship('Tag', backref='associated_tasks')

    def to_dict(self):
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
            'is_overdue': is_overdue,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'user_id': self.user_id
        }
    
class Tag(db.Model):
    __tablename__ = 'tags'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False)
    color = db.Column(db.String(7), default=DEFAULT_TAG_COLOR)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # 同一个用户下标签名不能重复
    __table_args__ = (db.UniqueConstraint('user_id', 'name', name='_user_tag_uc'),)

    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'color': self.color}
    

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