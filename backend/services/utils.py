"""团队与成员权限反查工具 — DB-Driven 实时校验，杜绝 JWT 缓存越权。"""

from db.models import TeamMember, Team
from utils.constants import TeamState
from utils.exceptions import BusinessRuleError


def get_user_role_in_team(user_id, team_id):
    """实时穿透 DB 反查用户在团队中的角色与在职状态。

    若用户已离队 (is_active == False)，返回 None（等同于非成员）。
    """
    if not team_id:
        return None
    membership = TeamMember.query.filter_by(
        user_id=user_id, team_id=team_id, is_active=True
    ).first()
    return membership.role if membership else None


def get_active_team(team_code):
    """通过 team_code 获取活跃团队，自动拦截已解散团队。

    Returns:
        Team ORM 实例

    Raises:
        BusinessRuleError: 团队已解散 (映射为 403)
        ValueError: 团队不存在 (映射为 404)
    """
    team = Team.query.filter_by(code=team_code).first()
    if team is None:
        raise ValueError("Team not found")

    if team.is_active == TeamState.DISSOLVED.value:
        raise BusinessRuleError("团队已解散，无法访问")

    return team
