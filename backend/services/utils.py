from db.models import TeamMember


def get_user_role_in_team(user_id, team_id):
    """辅助方法：获取用户在团队中的角色"""
    if not team_id:
        return None
    membership = TeamMember.query.filter_by(user_id=user_id, team_id=team_id).first()
    return membership.role if membership else None
