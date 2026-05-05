class NotFoundError(Exception):
    """用于区分 404 Not Found 和 400 Bad Request"""
    pass