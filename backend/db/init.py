# backend/db/__init__.py
from db.database import db
from db.models import User, Task, Tag

__all__ = ['db', 'User', 'Task', 'Tag']