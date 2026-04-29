# backend/db/__init__.py
from .database import db
# 冗余代码：项目内模型均从 db.models 显式导入，不再通过 db 包重新导出。
# from .models import User, Task, Tag

__all__ = ['db']
# 冗余代码：User/Task/Tag 的包级导出已停用，避免产生未使用导入。
# __all__ = ['db', 'User', 'Task', 'Tag']
