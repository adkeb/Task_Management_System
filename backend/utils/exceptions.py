class NotFoundError(Exception):
    """用于区分 404 Not Found 和 400 Bad Request"""
    pass


class BusinessRuleError(Exception):
    """业务规则熔断异常 — 用于在架构对齐期间阻断不安全的写路径"""
    pass