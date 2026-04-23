# services/tag_service.py
from db.models import Tag, TeamMember, TeamRole
from db import db

class TagService:
    @staticmethod
    def check_tag_permission(tag_id, user_id, required_role=None):
        tag = Tag.query.get(tag_id)
        if not tag:
            return False, "标签不存在"
        
        if tag.user_id: # 个人标签
            return tag.user_id == user_id, "无权访问该个人标签"
        
        if tag.team_id: # 团队标签
            membership = TeamMember.query.filter_by(user_id=user_id, team_id=tag.team_id).first()
            if not membership:
                return False, "非团队成员"
            if required_role and membership.role != required_role:
                return False, f"该操作需要 {required_role} 权限"
            return True, None
        
        return False, "非法标签"