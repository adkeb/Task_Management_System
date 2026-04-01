import time
from collections import defaultdict
from threading import Lock
from config import Config

class LoginLimiter:
    """
    登录尝试限制器，用于防止暴力破解攻击。
    限制规则：
    - 用户级别：15分钟内同一用户名登录失败5次，该用户名在30分钟内无法登录
    """

    def __init__(self):
        # 用户名到失败记录的映射，每条记录为 (timestamp, count)
        self.username_failures = defaultdict(list)
        # 用户名封禁记录，值为封禁结束时间
        self.username_bans = {}
        # 线程锁，用于线程安全操作
        self.lock = Lock()

        # 配置参数（开发环境使用更宽松的限制）
        if Config.IS_DEVELOPMENT:
            self.USERNAME_MAX_ATTEMPTS = 10  # 开发环境最大失败尝试次数
            self.USERNAME_WINDOW = 15 * 60   # 用户名失败计数窗口（15分钟）
            self.USERNAME_BAN_TIME = 5 * 60  # 开发环境用户名封禁时间（5分钟）
        else:
            # 生产环境参数
            self.USERNAME_MAX_ATTEMPTS = 5   # 用户名最大失败尝试次数
            self.USERNAME_WINDOW = 15 * 60   # 用户名失败计数窗口（15分钟）
            self.USERNAME_BAN_TIME = 30 * 60 # 用户名封禁时间（30分钟）

    def _cleanup_old_records(self):
        """清理过期的登录失败记录"""
        current_time = time.time()

        # 清理用户名失败记录
        for username in list(self.username_failures.keys()):
            self.username_failures[username] = [
                record for record in self.username_failures[username]
                if current_time - record[0] < self.USERNAME_WINDOW
            ]
            if not self.username_failures[username]:
                del self.username_failures[username]

        # 清理过期的用户名封禁
        for username in list(self.username_bans.keys()):
            if self.username_bans[username] < current_time:
                del self.username_bans[username]

    def is_allowed(self, username):
        """
        检查给定用户名是否被允许登录

        Args:
            username: 用户名

        Returns:
            tuple: (允许登录, 原因, 剩余封禁时间(秒))
        """
        with self.lock:
            self._cleanup_old_records()

            current_time = time.time()

            # 检查用户名是否被封禁
            if username in self.username_bans:
                remaining_time = int(self.username_bans[username] - current_time)
                if remaining_time > 0:
                    return False, "用户名临时锁定", remaining_time

            return True, None, 0

    def record_success(self, username):
        """记录成功的登录，清除该用户名的失败记录"""
        with self.lock:
            if username in self.username_failures:
                del self.username_failures[username]

    def record_failure(self, username):
        """
        记录失败的登录尝试，如果达到限制则进行封禁

        Args:
            username: 用户名

        Returns:
            bool: 用户名是否被封禁
        """
        with self.lock:
            self._cleanup_old_records()

            current_time = time.time()
            username_banned = False

            # 记录用户名失败
            self.username_failures[username].append((current_time, None))
            recent_failures = [
                f for f in self.username_failures[username]
                if current_time - f[0] < self.USERNAME_WINDOW
            ]

            # 如果用户名失败次数达到阈值，则封禁
            if len(recent_failures) >= self.USERNAME_MAX_ATTEMPTS:
                self.username_bans[username] = current_time + self.USERNAME_BAN_TIME
                username_banned = True

            return username_banned

    def get_remaining_attempts(self, username):
        """获取剩余的登录尝试次数"""
        with self.lock:
            self._cleanup_old_records()

            current_time = time.time()

            # 用户名剩余尝试次数
            username_failures = [
                f for f in self.username_failures.get(username, [])
                if current_time - f[0] < self.USERNAME_WINDOW
            ]
            username_attempts_left = max(0, self.USERNAME_MAX_ATTEMPTS - len(username_failures))

            return username_attempts_left


# 全局实例
limiter = LoginLimiter()