# backend/db/init_db.py
#!/usr/bin/env python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from db import db
from db.models import User, Task, Tag
from datetime import datetime, timedelta

def init_database():
    """初始化数据库"""
    app = create_app()
    
    with app.app_context():
        # 删除所有表
        db.drop_all()
        print("✓ 已删除所有表")
        
        # 创建所有表
        db.create_all()
        print("✓ 已创建所有表")
        
        # 创建测试数据
        create_test_data()

def create_test_data():
    """创建测试数据"""
    
    # 1. 创建测试用户
    test_user = User(
        username='testuser', 
        nickname='测试用户',
        bio='这是一个测试账号，用于演示系统功能'
    )
    test_user.set_password('test123')
    db.session.add(test_user)
    db.session.commit()
    print(f"✓ 已创建测试用户: testuser (密码: test123)")
    
    # 2. 创建测试标签
    tags = []
    tags_data = [
        {'name': '工作', 'color': '#3B82F6'},  # 蓝色
        {'name': '个人', 'color': '#10B981'},  # 绿色
        {'name': '学习', 'color': '#F59E0B'},  # 橙色
        {'name': '紧急', 'color': '#EF4444'}   # 红色
    ]
    
    for tag_data in tags_data:
        tag = Tag(
            name=tag_data['name'],
            color=tag_data['color'],
            user_id=test_user.id
        )
        db.session.add(tag)
        tags.append(tag)
    
    db.session.commit()
    print(f"✓ 已创建 {len(tags)} 个测试标签")
    
    # 3. 创建测试任务
    tasks_data = [
        {
            'title': '完成项目报告',
            'description': '编写项目总结报告，包含技术难点和解决方案',
            'status': 'in_progress',
            'priority': 'high',
            'deadline': datetime.utcnow() + timedelta(days=2),
            'tag': tags[0]  # 工作
        },
        {
            'title': '学习Flask框架',
            'description': '学习Flask蓝图和JWT认证',
            'status': 'pending',
            'priority': 'medium',
            'deadline': datetime.utcnow() + timedelta(days=5),
            'tag': tags[2]  # 学习
        },
        {
            'title': '代码审查',
            'description': '审查团队成员提交的代码',
            'status': 'done',
            'priority': 'low',
            'deadline': datetime.utcnow() - timedelta(days=1),
            'tag': tags[0]  # 工作
        },
        {
            'title': '买日用品',
            'description': '洗发水、牙膏、纸巾',
            'status': 'pending',
            'priority': 'medium',
            'deadline': datetime.utcnow() + timedelta(hours=12),
            'tag': tags[1]  # 个人
        }
    ]
    
    for task_data in tasks_data:
        task = Task(
            title=task_data['title'],
            description=task_data['description'],
            status=task_data['status'],
            priority=task_data['priority'],
            deadline=task_data['deadline'],
            user_id=test_user.id,
            tag_id=task_data['tag'].id
        )
        db.session.add(task)
    
    db.session.commit()
    print(f"✓ 已创建 {len(tasks_data)} 个测试任务")
    
    print("\n" + "="*50)
    print("数据库初始化完成！")
    print(f"测试用户: testuser / test123")
    print("="*50)

if __name__ == '__main__':
    init_database()