# backend/db/init_db.py
#!/usr/bin/env python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from db import db
from db.models import User, Task, Tag
from datetime import datetime, timedelta
from db.test_data import INITIAL_TAGS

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
        
if __name__ == '__main__':
    init_database()