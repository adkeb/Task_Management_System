from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import case, nullslast, func
from sqlalchemy.orm import joinedload
from datetime import datetime
from db import db
from db.models import Task
from db.models import Tag
from datetime import datetime
import math
from utils.constants import (
    DEFAULT_PAGE, DEFAULT_PAGE_SIZE, 
    HTTP_OK, HTTP_BAD_REQUEST, HTTP_NOT_FOUND, HTTP_CREATED, DEFAULT_TAG_COLOR
)

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('', methods=['GET'])
@jwt_required()
def get_tasks():
    user_id = get_jwt_identity()
    # query = Task.query.filter_by(user_id=user_id)
    query = Task.query.options(joinedload(Task.tag_ref)).filter_by(user_id=user_id)


    # 全景图只返回坐标计算需要的核心字段，减少网络传输负担
    view = request.args.get('view')
    if view == 'compact':
        return jsonify([{
            "id": t.id,
            "p": t.priority, # 缩写键名进一步减小 JSON 体积
            "s": t.status,
            "d": t.deadline.isoformat() if t.deadline else None,
            "c": t.tag_ref.color if t.tag_ref else DEFAULT_TAG_COLOR,
        } for t in query.all()])
    
    # 获取筛选参数
    tag_id = request.args.get('tag_id', type=int)
    # 标签筛选
    if tag_id is not None:
        if tag_id == 0: # 约定 0 为无标签
            query = query.filter(Task.tag_id == None)
        else:
            query = query.filter_by(tag_id=tag_id)

    # 自定义排序映射
    # 优先级映射：high(3) > medium(2) > low(1)
    priority_order = case(
        { 'high': 3, 'medium': 2, 'low': 1 },
        value=Task.priority
    )
    # 状态映射：in_progress(3) > pending(2) > done(1) 
    status_order = case(
        { 'in_progress': 3, 'pending': 2, 'done': 1 },
        value=Task.status
    )
    # 获取排序参数
    sort_by = request.args.get('sort_by', 'created_at') # 默认创建时间
    if sort_by == 'priority':
        sort_field = priority_order
    elif sort_by == 'status':
        sort_field = status_order
    elif sort_by == 'deadline': 
        sort_field = Task.deadline
    else:
        sort_field = Task.created_at
    # 获取排序方式参数
    order = request.args.get('order', 'desc') # desc 或 asc
    # nullslast处理deadline 为空的任务放在最后
    if order == 'asc':
        query = query.order_by(nullslast(sort_field.asc()))
    else:
        query = query.order_by(nullslast(sort_field.desc()))

    # 兼容处理：尝试获取分页参数，不设置默认值，如果无分页参数则返回所有任务
    page_attr = request.args.get('page', type=int)
    size_attr = request.args.get('size', type=int)
    if page_attr is None and size_attr is None:
        tasks = query.order_by(Task.created_at.desc()).all()
        return jsonify([task.to_dict() for task in tasks]), HTTP_OK
    
    page = page_attr if page_attr is not None else DEFAULT_PAGE
    size = size_attr if size_attr is not None else DEFAULT_PAGE_SIZE

    total = query.count()
    tasks = query.offset((page - 1) * size).limit(size).all()
    pages = math.ceil(total / size)

    return jsonify({
        "items": [task.to_dict() for task in tasks],
        "total": total,
        "page": page,
        "size": size,
        "pages": pages
    }), HTTP_OK

def validate_tag_ownership(tag_id, user_id):
    """
    检查标签是否存在且属于该用户
    返回: (is_valid, error_message)
    """
    if tag_id is None:
        return True, None
    tag = Tag.query.filter_by(id=tag_id, user_id=user_id).first()
    if not tag:
        return False, "所选标签不存在或无权访问"
    return True, None

@tasks_bp.route('', methods=['POST'])
@jwt_required()
def create_task():
    user_id = get_jwt_identity()
    data = request.get_json()

    title = data.get('title')
    if not title:
        return jsonify({'error': '标题不能为空'}), HTTP_BAD_REQUEST

    description = data.get('description', '')
    status = data.get('status', 'pending')
    priority = data.get('priority', 'medium')
    deadline_str = data.get('deadline')
    tag_id = data.get('tag_id')
    is_valid, error_msg = validate_tag_ownership(tag_id, user_id)
    if not is_valid:
        return jsonify({'error': error_msg}), HTTP_NOT_FOUND
    if status not in ['pending', 'in_progress', 'done']:
        return jsonify({'error': '无效的状态值'}), HTTP_BAD_REQUEST
    if priority not in ['low', 'medium', 'high']:
        return jsonify({'error': '无效的优先级'}), HTTP_BAD_REQUEST

    deadline = None
    if deadline_str:
        try:
            deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': '截止时间格式无效，请使用ISO8601格式'}), HTTP_BAD_REQUEST

    task = Task(
        title=title,
        description=description,
        status=status,
        priority=priority,
        deadline=deadline,
        user_id=user_id,
        tag_id=tag_id
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), HTTP_CREATED

@tasks_bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    user_id = get_jwt_identity()
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'error': '任务不存在或无权访问'}), HTTP_NOT_FOUND
    return jsonify(task.to_dict()), HTTP_OK

@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    user_id = get_jwt_identity()
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'error': '任务不存在或无权访问'}), HTTP_NOT_FOUND

    data = request.get_json()
    if 'title' in data:
        if not data['title']:
            return jsonify({'error': '标题不能为空'}), HTTP_BAD_REQUEST
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if 'tag_id' in data:
        tag_id = data['tag_id']
        is_valid, error_msg = validate_tag_ownership(tag_id, user_id)
        if not is_valid:
            return jsonify({'error': error_msg}), HTTP_NOT_FOUND
        task.tag_id = tag_id
    if 'status' in data:
        if data['status'] not in ['pending', 'in_progress', 'done']:
            return jsonify({'error': '无效的状态值'}), HTTP_BAD_REQUEST
        task.status = data['status']
    if 'priority' in data:
        if data['priority'] not in ['low', 'medium', 'high']:
            return jsonify({'error': '无效的优先级'}), HTTP_BAD_REQUEST
        task.priority = data['priority']
    if 'deadline' in data:
        deadline_str = data['deadline']
        if deadline_str:
            try:
                task.deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
            except ValueError:
                return jsonify({'error': '截止时间格式无效'}), HTTP_BAD_REQUEST
        else:
            task.deadline = None

    task.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(task.to_dict()), HTTP_OK

@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    user_id = get_jwt_identity()
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({'error': '任务不存在或无权访问'}), HTTP_NOT_FOUND
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': '删除成功'}), HTTP_OK

@tasks_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_task_stats():
    user_id = get_jwt_identity()
    now = datetime.utcnow()

    # 状态统计
    status_stats = db.session.query(
        Task.status, func.count(Task.id)
    ).filter_by(user_id=user_id).group_by(Task.status).all()

    # 优先级统计
    priority_stats = db.session.query(
        Task.priority, func.count(Task.id)
    ).filter_by(user_id=user_id).group_by(Task.priority).all()

    # 标签统计
    tag_stats = db.session.query(
        Tag.name, func.count(Task.id)
    ).join(Task, Tag.id == Task.tag_id)\
     .filter(Task.user_id == user_id)\
     .group_by(Tag.name).all()

    # 过期任务统计 (未完成且 DDL 已过)
    overdue_count = Task.query.filter(
        Task.user_id == user_id,
        Task.status != 'done',
        Task.deadline < now
    ).count()

    return jsonify({
        "status": dict(status_stats),
        "priority": dict(priority_stats),
        "tags": dict(tag_stats),
        "overdue": overdue_count,
        "total": Task.query.filter_by(user_id=user_id).count()
    }), 200