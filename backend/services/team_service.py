import datetime
import random

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from db.database import db
from db.models import Team, TeamMember, TeamRole, User
from services.tag_service import TagService
from services.task_service import TaskService
from utils.constants import (
    HTTP_BAD_REQUEST,
    HTTP_CREATED,
    HTTP_FORBIDDEN,
    HTTP_NOT_FOUND,
    HTTP_OK,
    HTTP_SERVER_ERROR,
)


TEAM_NAME_MAX_LENGTH = 64
TEAM_DESCRIPTION_MAX_LENGTH = 255


class TeamServiceError(Exception):
    """团队业务异常，携带 API 层可直接映射的 HTTP 状态码。"""

    def __init__(self, message, status_code=HTTP_BAD_REQUEST):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class TeamService:
    """团队业务服务，集中管理团队、成员、标签和生命周期逻辑。"""

    @staticmethod
    def generate_team_code():
        while True:
            code = str(random.randint(1000000, 9999999))
            if not Team.query.filter_by(code=code).first():
                return code

    @staticmethod
    def resolve_team_by_code(team_code, dissolved_status=HTTP_FORBIDDEN):
        team = Team.query.filter_by(code=team_code).first()
        if not team:
            raise TeamServiceError("Team not found", HTTP_NOT_FOUND)
        if not team.is_active:
            raise TeamServiceError("Team has been dissolved", dissolved_status)
        return team

    @staticmethod
    def get_team_member(team_id, user_id, required_role=None):
        member = TeamMember.query.filter_by(
            team_id=team_id, user_id=user_id
        ).first()

        if not member:
            raise TeamServiceError("User is not a member of this team", HTTP_FORBIDDEN)
        if not member.is_active:
            raise TeamServiceError("User has left or been removed from this team", HTTP_FORBIDDEN)
        if required_role == TeamRole.OWNER.value and member.role != TeamRole.OWNER.value:
            raise TeamServiceError("Only team owner can perform this action", HTTP_FORBIDDEN)
        if required_role == TeamRole.ADMIN.value and member.role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
            raise TeamServiceError("Admin or owner permission required", HTTP_FORBIDDEN)
        return member

    @staticmethod
    def get_team_with_member(team_code, user_id, required_role=None):
        team = TeamService.resolve_team_by_code(team_code)
        member = TeamService.get_team_member(team.id, user_id, required_role)
        return team, member

    @staticmethod
    def create_team(user_id, data):
        name, description = TeamService._validate_team_payload(data)
        team = Team(
            name=name,
            description=description,
            owner_id=user_id,
            code=TeamService.generate_team_code(),
        )

        try:
            db.session.add(team)
            db.session.flush()
            db.session.add(TeamMember(
                team_id=team.id,
                user_id=user_id,
                role=TeamRole.OWNER.value,
            ))
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise TeamServiceError("Failed to create team", HTTP_SERVER_ERROR) from exc

        return {
            "message": "Team created successfully",
            "team": {
                "id": team.code,
                "name": team.name,
                "description": team.description,
                "owner_id": team.owner_id,
                "created_at": team.created_at.isoformat() if team.created_at else None,
            },
        }, HTTP_CREATED

    @staticmethod
    def list_user_teams(user_id):
        memberships = TeamMember.query.filter_by(user_id=user_id, is_active=True).all()
        teams = []
        for membership in memberships:
            team = membership.team
            if not team.is_active:
                continue
            teams.append({
                "id": team.code,
                "name": team.name,
                "description": team.description,
                "role": membership.role,
                "created_at": team.created_at.isoformat() if team.created_at else None,
                "member_count": TeamMember.query.filter_by(team_id=team.id, is_active=True).count(),
            })
        return {"teams": teams}, HTTP_OK

    @staticmethod
    def get_team_details(team_code, user_id):
        team, current_member = TeamService.get_team_with_member(team_code, user_id)
        members = TeamMember.query.filter_by(team_id=team.id, is_active=True).all()
        return {
            "team": {
                "id": team.code,
                "name": team.name,
                "description": team.description,
                "owner_id": team.owner_id,
                "created_at": team.created_at.isoformat() if team.created_at else None,
                "members": [TeamService._serialize_member(member) for member in members],
                "current_user_role": current_member.role,
            }
        }, HTTP_OK

    @staticmethod
    def add_member(team_code, owner_id, data):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        user = TeamService._resolve_invited_user(data)

        existing = TeamMember.query.filter_by(team_id=team.id, user_id=user.id).first()
        if existing:
            if existing.is_active:
                raise TeamServiceError("User is already a member of this team", HTTP_BAD_REQUEST)
            existing.is_active = True
            existing.role = TeamRole.MEMBER.value
            existing.left_at = None
            db.session.commit()
            return {
                "message": "Member re-invited successfully",
                "member": TeamService._member_payload(user, TeamRole.MEMBER.value),
            }, HTTP_OK

        try:
            db.session.add(TeamMember(
                team_id=team.id,
                user_id=user.id,
                role=TeamRole.MEMBER.value,
            ))
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise TeamServiceError("Failed to add member", HTTP_SERVER_ERROR) from exc

        return {
            "message": "Member added successfully",
            "member": TeamService._member_payload(user, TeamRole.MEMBER.value),
        }, HTTP_CREATED

    @staticmethod
    def update_member_role(team_code, owner_id, target_user_id, data):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        if target_user_id == owner_id:
            raise TeamServiceError("Cannot modify your own role", HTTP_BAD_REQUEST)

        if not data or not data.get("role"):
            raise TeamServiceError("role is required", HTTP_BAD_REQUEST)

        new_role = TeamService._normalize_role(data["role"])
        if not new_role:
            raise TeamServiceError('Invalid role. Must be "admin" or "member"', HTTP_BAD_REQUEST)

        member = TeamMember.query.filter_by(team_id=team.id, user_id=target_user_id).first()
        if not member:
            raise TeamServiceError("User is not a member of this team", HTTP_NOT_FOUND)
        if member.role == TeamRole.OWNER.value:
            raise TeamServiceError("Cannot modify owner role", HTTP_BAD_REQUEST)

        member.role = new_role
        try:
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise TeamServiceError("Failed to update role", HTTP_SERVER_ERROR) from exc

        return {
            "message": f"Member role updated to {new_role} successfully",
            "user_id": target_user_id,
            "new_role": new_role,
        }, HTTP_OK

    @staticmethod
    def transfer_ownership(team_code, owner_id, data):
        team, current_member = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        if not data or not data.get("user_id"):
            raise TeamServiceError("user_id is required", HTTP_BAD_REQUEST)

        try:
            new_owner_id = int(data["user_id"])
        except (TypeError, ValueError) as exc:
            raise TeamServiceError("user_id must be an integer", HTTP_BAD_REQUEST) from exc

        if new_owner_id == owner_id:
            raise TeamServiceError("Cannot transfer ownership to yourself", HTTP_BAD_REQUEST)

        target_member = TeamMember.query.filter_by(team_id=team.id, user_id=new_owner_id).first()
        if not target_member:
            raise TeamServiceError("User is not a member of this team", HTTP_NOT_FOUND)

        existing_owners = TeamMember.query.filter_by(team_id=team.id, role=TeamRole.OWNER.value).all()
        if len(existing_owners) > 1 or (len(existing_owners) == 1 and existing_owners[0].user_id != owner_id):
            raise TeamServiceError("Ownership transfer failed: inconsistent owner state", HTTP_BAD_REQUEST)

        current_member.role = TeamRole.ADMIN.value
        target_member.role = TeamRole.OWNER.value
        team.owner_id = new_owner_id

        try:
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise TeamServiceError("Failed to transfer ownership", HTTP_SERVER_ERROR) from exc

        return {
            "message": "Ownership transferred successfully",
            "previous_owner": {"user_id": owner_id, "new_role": TeamRole.ADMIN.value},
            "new_owner": {"user_id": new_owner_id, "new_role": TeamRole.OWNER.value},
        }, HTTP_OK

    @staticmethod
    def remove_member(team_code, owner_id, target_user_id):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        if target_user_id == owner_id:
            raise TeamServiceError("不能移出自己", HTTP_BAD_REQUEST)

        member = TeamMember.query.filter_by(team_id=team.id, user_id=target_user_id, is_active=True).first()
        if not member:
            raise TeamServiceError("用户不是团队成员", HTTP_NOT_FOUND)
        if member.role == TeamRole.OWNER.value:
            raise TeamServiceError("不能移出团队所有者", HTTP_BAD_REQUEST)

        task_handling = TaskService.handle_member_leave_team(team.id, target_user_id)
        member.is_active = False
        member.left_at = TeamService._now()
        db.session.commit()
        return {"message": "成员已移除", "task_handling": task_handling}, HTTP_OK

    @staticmethod
    def leave_team(team_code, user_id):
        team, member = TeamService.get_team_with_member(team_code, user_id)
        if member.role == TeamRole.OWNER.value:
            raise TeamServiceError("Owner 不能直接退出，请使用转让接口", HTTP_BAD_REQUEST)

        task_handling = TaskService.handle_member_leave_team(team.id, user_id)
        member.is_active = False
        member.left_at = TeamService._now()
        db.session.commit()
        return {"message": "已退出团队", "task_handling": task_handling}, HTTP_OK

    @staticmethod
    def list_available_members(team_code, owner_id, search=""):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        member_ids = [member.user_id for member in TeamMember.query.filter_by(team_id=team.id).all()]
        query = User.query.filter(User.id.notin_(member_ids))
        if search:
            query = query.filter(or_(User.username.contains(search), User.email.contains(search)))

        return {
            "users": [
                {"id": user.id, "username": user.username, "email": user.email}
                for user in query.limit(20).all()
            ]
        }, HTTP_OK

    @staticmethod
    def get_team_tags(team_code, user_id):
        team = TeamService.resolve_team_by_code(team_code, dissolved_status=HTTP_NOT_FOUND)
        tags = TagService.get_team_tags(team.id, user_id)
        return [tag.to_dict() for tag in tags], HTTP_OK

    @staticmethod
    def create_team_tag(team_code, user_id, data):
        team = TeamService.resolve_team_by_code(team_code, dissolved_status=HTTP_NOT_FOUND)
        tag = TagService.create_tag(user_id, data, team_id=team.id)
        return tag.to_dict(), HTTP_CREATED

    @staticmethod
    def update_team_tag(team_code, user_id, tag_id, data):
        team = TeamService.resolve_team_by_code(team_code, dissolved_status=HTTP_NOT_FOUND)
        tag = TagService.update_tag(tag_id, user_id, data, team_id=team.id)
        return tag.to_dict(), HTTP_OK

    @staticmethod
    def delete_team_tag(team_code, user_id, tag_id):
        team = TeamService.resolve_team_by_code(team_code, dissolved_status=HTTP_NOT_FOUND)
        TagService.delete_tag(tag_id, user_id, team_id=team.id)
        return {"message": "团队标签已删除"}, HTTP_OK

    @staticmethod
    def owner_leave_with_transfer(team_code, owner_id, successor_id=None):
        team, owner_member = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        try:
            task_handling = TaskService.handle_member_leave_team(team.id, owner_id, is_owner_leaving=True)
        except Exception as exc:
            raise TeamServiceError(str(exc), HTTP_BAD_REQUEST) from exc

        if successor_id:
            successor = TeamService._get_explicit_successor(team.id, successor_id)
        else:
            successor = TeamService._pick_successor(team, owner_id)

        successor.role = TeamRole.OWNER.value
        team.owner_id = successor.user_id
        owner_member.is_active = False
        owner_member.left_at = TeamService._now()
        owner_member.role = TeamRole.MEMBER.value
        db.session.commit()

        return {
            "message": "所有权转让成功，已离开团队",
            "successor_id": team.owner_id,
            "task_handling": task_handling,
        }, HTTP_OK

    @staticmethod
    def set_deputy_owner(team_code, owner_id, deputy_id):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        if not deputy_id:
            raise TeamServiceError("deputy_owner_id is required", HTTP_BAD_REQUEST)
        try:
            deputy_id = int(deputy_id)
        except (TypeError, ValueError) as exc:
            raise TeamServiceError("deputy_owner_id must be an integer", HTTP_BAD_REQUEST) from exc
        if deputy_id == owner_id:
            raise TeamServiceError("不能将自己设为副 Owner", HTTP_BAD_REQUEST)

        deputy = TeamMember.query.filter_by(team_id=team.id, user_id=deputy_id, is_active=True).first()
        if not deputy:
            raise TeamServiceError("目标用户不是团队有效成员", HTTP_NOT_FOUND)

        team.deputy_owner_id = deputy_id
        db.session.commit()
        return {
            "message": f"已设置 {deputy.user.username} 为副 Owner",
            "deputy_owner_id": deputy_id,
            "deputy_owner_name": deputy.user.username,
        }, HTTP_OK

    @staticmethod
    def get_deputy_owner(team_code, user_id):
        team, _ = TeamService.get_team_with_member(team_code, user_id)
        deputy = None
        if team.deputy_owner_id:
            deputy_user = db.session.get(User, team.deputy_owner_id)
            if deputy_user:
                deputy = {
                    "id": deputy_user.id,
                    "username": deputy_user.username,
                    "nickname": deputy_user.nickname,
                }
        return {"deputy_owner": deputy}, HTTP_OK

    @staticmethod
    def remove_deputy_owner(team_code, owner_id):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        team.deputy_owner_id = None
        db.session.commit()
        return {"message": "副 Owner 已移除"}, HTTP_OK

    @staticmethod
    def dissolve_team(team_code, owner_id):
        team, _ = TeamService.get_team_with_member(team_code, owner_id, TeamRole.OWNER.value)
        task_conversion = TaskService.handle_team_dissolution(team.id, owner_id)
        now = TeamService._now()
        team.is_active = False
        TeamMember.query.filter_by(team_id=team.id, is_active=True).update({
            "is_active": False,
            "left_at": now,
        })
        db.session.commit()
        return {"message": "团队已解散", "task_conversion": task_conversion}, HTTP_OK

    @staticmethod
    def _validate_team_payload(data):
        if not data:
            raise TeamServiceError("Team name is required", HTTP_BAD_REQUEST)

        name = str(data.get("name", "")).strip()
        description = str(data.get("description", "")).strip()
        if not name:
            raise TeamServiceError("Team name is required", HTTP_BAD_REQUEST)
        if len(name) > TEAM_NAME_MAX_LENGTH:
            raise TeamServiceError(f"Team name must be at most {TEAM_NAME_MAX_LENGTH} characters", HTTP_BAD_REQUEST)
        if len(description) > TEAM_DESCRIPTION_MAX_LENGTH:
            raise TeamServiceError(
                f"Team description must be at most {TEAM_DESCRIPTION_MAX_LENGTH} characters",
                HTTP_BAD_REQUEST,
            )
        return name, description

    @staticmethod
    def _normalize_role(role):
        if not isinstance(role, str):
            return None
        normalized = role.strip().lower()
        valid_roles = {TeamRole.ADMIN.value, TeamRole.MEMBER.value}
        return normalized if normalized in valid_roles else None

    @staticmethod
    def _serialize_member(member):
        user = member.user
        return {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "email": user.email,
            "role": member.role,
            "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        }

    @staticmethod
    def _member_payload(user, role):
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": role,
        }

    @staticmethod
    def _resolve_invited_user(data):
        if not data:
            raise TeamServiceError("user_id or username is required", HTTP_BAD_REQUEST)
        if data.get("user_id"):
            try:
                user = db.session.get(User, int(data["user_id"]))
            except (TypeError, ValueError) as exc:
                raise TeamServiceError("user_id must be an integer", HTTP_BAD_REQUEST) from exc
        elif data.get("username"):
            user = User.query.filter_by(username=str(data["username"]).strip()).first()
        else:
            raise TeamServiceError("user_id or username is required", HTTP_BAD_REQUEST)

        if not user:
            raise TeamServiceError("User not found", HTTP_NOT_FOUND)
        return user

    @staticmethod
    def _get_explicit_successor(team_id, successor_id):
        try:
            successor_id = int(successor_id)
        except (TypeError, ValueError) as exc:
            raise TeamServiceError("successor_id must be an integer", HTTP_BAD_REQUEST) from exc

        successor = TeamMember.query.filter_by(
            team_id=team_id, user_id=successor_id, is_active=True
        ).first()
        if not successor:
            raise TeamServiceError("继任者必须是团队的有效成员", HTTP_BAD_REQUEST)
        return successor

    @staticmethod
    def _pick_successor(team, owner_id):
        successor = None
        if team.deputy_owner_id:
            successor = TeamMember.query.filter_by(
                team_id=team.id, user_id=team.deputy_owner_id, is_active=True
            ).first()
        if not successor:
            successor = TeamMember.query.filter_by(
                team_id=team.id, is_active=True
            ).filter(
                TeamMember.role == TeamRole.ADMIN.value,
                TeamMember.user_id != owner_id,
            ).first()
        if not successor:
            successor = TeamMember.query.filter_by(
                team_id=team.id, is_active=True
            ).filter(
                TeamMember.user_id != owner_id,
            ).first()
        if not successor:
            raise TeamServiceError("团队中没有其他活跃成员可供转让，请先解散团队", HTTP_BAD_REQUEST)
        return successor

    @staticmethod
    def _now():
        return datetime.datetime.now(datetime.timezone.utc)
