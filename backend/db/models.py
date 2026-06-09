from datetime import datetime, timezone
from sqlalchemy import event, UniqueConstraint
from enum import Enum
from werkzeug.security import generate_password_hash, check_password_hash
from .database import db
from .test_data import INITIAL_TAGS, INITIAL_TEAM_TAGS
from utils.constants import DEFAULT_TAG_NAME, DEFAULT_TAG_COLOR, DEFAULT_STATUS, DEFAULT_PRIORITY

class ActivityLogType(str, Enum):
    CREATE = "CREATE"
    UPDATE_INFO = "UPDATE_INFO"
    UPDATE_STATUS = "UPDATE_STATUS"
    DEPENDENCY_CHANGE = "DEPENDENCY_CHANGE"

class ActivityLogScope(str, Enum):
    PERSONAL = "PERSONAL"
    TEAM = "TEAM"

class ActivityLog(db.Model):
    __tablename__ = 'activity_log'
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, nullable=False)
    actor_name = db.Column(db.String(20), nullable=False)
    log_type = db.Column(db.String(20), nullable=False)
    target_id = db.Column(db.Integer, nullable=False)
    content = db.Column(db.String(500), nullable=False)
    scope = db.Column(db.String(10), nullable=False)
    team_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'actor_id': self.actor_id,
            'actor_name': self.actor_name,
            'log_type': self.log_type,
            'target_id': self.target_id,
            'content': self.content,
            'scope': self.scope,
            'team_id': self.team_id,
            'created_at': self.created_at.isoformat()
        }

task_dependencies = db.Table(
    'task_dependencies',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    db.Column('depends_on_id', db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    db.CheckConstraint('task_id != depends_on_id', name='no_self_dependency'),
    UniqueConstraint('task_id', 'depends_on_id', name='uq_task_dependency')
)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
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
            'email': self.email,
            'nickname': self.nickname,
            'avatar_url': self.avatar_url,
            'bio': self.bio,
            'created_at': self.created_at.isoformat()
        }

    tasks = db.relationship(
        'Task',
        foreign_keys='Task.user_id',
        backref='owner',
        lazy=True,
        cascade='all, delete-orphan',
        overlaps='creator,created_tasks'
    )

class TeamRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    
    def to_dict(self):
        return {"role": self.value}

class Team(db.Model):
    __tablename__ = 'teams'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(7), unique=True, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.String(255), default='')
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    deputy_owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 副 Owner
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # 关系
    owner = db.relationship('User', foreign_keys=[owner_id])
    deputy_owner = db.relationship('User', foreign_keys=[deputy_owner_id])
    members = db.relationship('TeamMember', backref='team', cascade="all, delete-orphan")
    tasks = db.relationship('Task', backref='team', lazy=True, cascade="all, delete-orphan")
    tags = db.relationship('Tag', backref='team', lazy=True, cascade="all, delete-orphan")

class TeamMember(db.Model):
    __tablename__ = 'team_members'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), primary_key=True)
    role = db.Column(db.String(20), default=TeamRole.MEMBER.value, nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    left_at = db.Column(db.DateTime, nullable=True)

    # 建立与用户的关联，方便反向查询用户在哪些团队
    user = db.relationship('User', backref=db.backref('team_memberships', cascade="all, delete-orphan"))

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500)) # 长度限制
    status = db.Column(db.String(20), default=DEFAULT_STATUS)
    priority = db.Column(db.String(10), default=DEFAULT_PRIORITY)
    deadline = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


    # 归属关系
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False) # 创建者
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=True) # NULL 表示个人任务
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True) # 执行者
    
    # 反向引用定义
    creator = db.relationship(
        'User',
        foreign_keys=[user_id],
        backref=db.backref('created_tasks', overlaps='owner,tasks'),
        overlaps='owner,tasks'
    )
    assignee = db.relationship('User', foreign_keys=[assignee_id], backref='assigned_tasks')

    # 删除标签时，任务的tag_id设置为NULL，即无标签
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id', ondelete='SET NULL'))
    tag_ref = db.relationship('Tag', backref='associated_tasks')

    def to_dict(self):
        now = datetime.now(timezone.utc)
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
            'user_id': self.user_id,
            'creator_name': self.creator.username if self.creator else None,
            'assignee_id': self.assignee_id, 
            'assignee_name': self.assignee.username if self.assignee else None,
            'team_id': self.team_id,
            'team_code': self.team.code if self.team else None,
            'team_name': self.team.name if self.team else None,
        }
    pending_reassign = db.Column(db.Boolean, default=False)

    dependencies = db.relationship(
        'Task',
        secondary=task_dependencies,
        primaryjoin=id == task_dependencies.c.task_id,
        secondaryjoin=id == task_dependencies.c.depends_on_id,
        backref=db.backref('dependent_tasks', lazy='dynamic'),
        lazy='dynamic'
    )
    
class Tag(db.Model):
    __tablename__ = 'tags'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False)
    color = db.Column(db.String(7), default=DEFAULT_TAG_COLOR)
    # 标签归属
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=True)
    
    # 约束：同一用户下/同一团队下标签名唯一
    __table_args__ = (
        db.UniqueConstraint('user_id', 'name', name='_user_tag_uc'),
        db.UniqueConstraint('team_id', 'name', name='_team_tag_uc'),
    )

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


@event.listens_for(Team, 'after_insert')
def provide_default_team_tags(mapper, connection, target):
    """
    当新的 Team 插入数据库后，自动触发此函数，为团队初始化默认标签
    """
    tag_table = Tag.__table__
    
    
    connection.execute(
        tag_table.insert(),
        [
            {
                "name": tag['name'], 
                "color": tag['color'], 
                "team_id": target.id,   # 绑定到刚创建的团队 ID
                "user_id": None         # 明确表明这是团队标签，而非个人标签
            } 
            for tag in INITIAL_TEAM_TAGS
        ]
    )