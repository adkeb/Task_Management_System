# backend/db/__init__.py
from .database import db
from .models import User, Task, Tag

__all__ = ['db', 'User', 'Task', 'Tag']