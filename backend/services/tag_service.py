from db.models import Tag, TeamRole
# 冗余代码：TagService 只需要角色字符串，不直接使用 TeamMember 模型。
# from db.models import TeamMember
from db import db
from utils.constants import MAX_TAGS, DEFAULT_TAG_COLOR
# 冗余代码：MAX_TAGS 曾被重复导入一次，保留说明即可。
# from utils.constants import MAX_TAGS
from services.utils import get_user_role_in_team

class TagService:
    @staticmethod
    def get_personal_tags(user_id):
        """获取用户的个人标签集"""
        return Tag.query.filter_by(user_id=user_id).all()

    @staticmethod
    def get_team_tags(team_id, user_id):
        """获取团队共享标签集，并校验成员身份"""
        # 校验当前用户是否在团队中
        membership = get_user_role_in_team(user_id, team_id)
        if not membership:
            raise PermissionError("您不属于该团队，无法访问团队标签")
        
        return Tag.query.filter_by(team_id=team_id).all()

    @staticmethod
    def create_tag(user_id, data, team_id=None):
        """
        创建标签：支持个人或团队
        team_id 为 None 时创建个人标签，否则创建团队标签
        """
        name = data.get('name', '').strip()
        color = data.get('color', DEFAULT_TAG_COLOR)

        if not name:
            raise ValueError("标签名称不能为空")

        if team_id:
            # 只有 Owner 可以创建/管理团队标签集
            membership = get_user_role_in_team(user_id, team_id)
            if not membership or membership != TeamRole.OWNER:
                raise PermissionError("只有团队拥有者可以管理团队标签")
            if Tag.query.filter_by(team_id=team_id).count() >= MAX_TAGS:
                raise ValueError(f"团队标签数量已达上限 ({MAX_TAGS})")
            # 校验团队内同名
            if Tag.query.filter_by(team_id=team_id, name=name).first():
                raise ValueError("该团队下已存在同名标签")

            new_tag = Tag(name=name, color=color, team_id=team_id)
        else:
            # 个人标签数量限制
            if Tag.query.filter_by(user_id=user_id).count() >= MAX_TAGS:
                raise ValueError(f"个人标签数量已达上限 ({MAX_TAGS})")
            
            if Tag.query.filter_by(user_id=user_id, name=name).first():
                raise ValueError("该标签名称已存在")
                
            new_tag = Tag(name=name, color=color, user_id=user_id)

        db.session.add(new_tag)
        db.session.commit()
        return new_tag
