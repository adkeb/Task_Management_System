import random
import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.database import db
from db.models import User, Team, TeamMember, Task, TeamRole
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_
from services.tag_service import TagService
from services.task_service import TaskService
from utils.constants import (
    HTTP_OK,
    HTTP_CREATED,
    HTTP_BAD_REQUEST,
    HTTP_FORBIDDEN,
    HTTP_NOT_FOUND,
    HTTP_SERVER_ERROR,
)

teams_bp = Blueprint('teams', __name__, url_prefix='/api/teams')

TEAM_NAME_MAX_LENGTH = 64
TEAM_DESCRIPTION_MAX_LENGTH = 255


def generate_team_code():
    """生成 7 位不重复的团队编号"""
    while True:
        code = str(random.randint(1000000, 9999999))
        if not Team.query.filter_by(code=code).first():
            return code


def _current_user_id():
    """返回当前 JWT 中的用户 ID。"""
    return int(get_jwt_identity())


def _error(message, status_code):
    """构造统一错误响应，便于前端展示失败原因。"""
    return jsonify({'error': message, 'message': message}), status_code


def _normalize_role(role):
    """将前端传入的 Owner/Admin/Member 等角色值统一为小写枚举值。"""
    if not isinstance(role, str):
        return None

    normalized_role = role.strip().lower()
    valid_roles = {TeamRole.ADMIN.value, TeamRole.MEMBER.value}
    return normalized_role if normalized_role in valid_roles else None


def _validate_team_payload(data):
    """校验团队创建参数并返回清洗后的名称与描述。"""
    if not data:
        raise ValueError('Team name is required')

    name = str(data.get('name', '')).strip()
    description = str(data.get('description', '')).strip()
    if not name:
        raise ValueError('Team name is required')
    if len(name) > TEAM_NAME_MAX_LENGTH:
        raise ValueError(f'Team name must be at most {TEAM_NAME_MAX_LENGTH} characters')
    if len(description) > TEAM_DESCRIPTION_MAX_LENGTH:
        raise ValueError(f'Team description must be at most {TEAM_DESCRIPTION_MAX_LENGTH} characters')

    return name, description


def _serialize_member(member):
    """将团队成员关系转换为前端需要的成员对象。"""
    user = member.user
    return {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'email': user.email,
        'role': member.role,
        'joined_at': member.joined_at.isoformat() if member.joined_at else None
    }


def resolve_team_by_code(team_code):
    """通过 team_code 查找团队，返回 (team, error_msg)"""
    team = Team.query.filter_by(code=team_code).first()
    if not team:
        return None, 'Team not found'
    return team, None


def check_team_permission(team_id, user_id, required_role=None):
    """检查用户在团队中的权限"""
    team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()

    if not team_member:
        return None, "User is not a member of this team"

    if required_role == TeamRole.OWNER.value and team_member.role != TeamRole.OWNER.value:
        return None, "Only team owner can perform this action"

    if required_role == TeamRole.ADMIN.value and team_member.role not in [TeamRole.OWNER.value, TeamRole.ADMIN.value]:
        return None, "Admin or owner permission required"

    return team_member, None


def _get_team_from_code(team_code, user_id, required_role=None):
    """通过 code 解析团队并检查权限，返回 (team, team_member, error)"""
    team, error = resolve_team_by_code(team_code)
    if error:
        return None, None, error

    team_member, error = check_team_permission(team.id, user_id, required_role)
    if error:
        return team, None, error

    return team, team_member, None


# 1. 创建团队
@teams_bp.route('', methods=['POST'])
@jwt_required()
def create_team():
    """创建团队，创建者自动成为Owner"""
    current_user_id = _current_user_id()
    data = request.get_json() or {}
    try:
        team_name, team_description = _validate_team_payload(data)
    except ValueError as error:
        return _error(str(error), HTTP_BAD_REQUEST)

    team = Team(
        name=team_name,
        description=team_description,
        owner_id=current_user_id,
        code=generate_team_code()
    )

    try:
        db.session.add(team)
        db.session.flush()

        team_member = TeamMember(
            team_id=team.id,
            user_id=current_user_id,
            role=TeamRole.OWNER.value
        )
        db.session.add(team_member)
        db.session.commit()

        return jsonify({
            'message': 'Team created successfully',
            'team': {
                'id': team.code,
                'name': team.name,
                'description': team.description,
                'owner_id': team.owner_id,
                'created_at': team.created_at.isoformat() if team.created_at else None
            }
        }), HTTP_CREATED

    except IntegrityError:
        db.session.rollback()
        return _error('Failed to create team', HTTP_SERVER_ERROR)


# 2. 获取用户的所有团队
@teams_bp.route('', methods=['GET'])
@jwt_required()
def get_user_teams():
    """获取当前用户加入的所有团队"""
    current_user_id = _current_user_id()

    memberships = TeamMember.query.filter_by(user_id=current_user_id).all()

    teams = []
    for membership in memberships:
        team = membership.team
        teams.append({
            'id': team.code,
            'name': team.name,
            'description': team.description,
            'role': membership.role,
            'created_at': team.created_at.isoformat() if team.created_at else None,
            'member_count': TeamMember.query.filter_by(team_id=team.id).count()
        })

    return jsonify({'teams': teams}), HTTP_OK


# 3. 获取团队详情和成员列表
@teams_bp.route('/<team_code>', methods=['GET'])
@jwt_required()
def get_team_details(team_code):
    """获取团队详情和成员列表"""
    current_user_id = _current_user_id()

    team, team_member, error = _get_team_from_code(team_code, current_user_id)
    if error:
        return _error(error, HTTP_FORBIDDEN if team else HTTP_NOT_FOUND)

    members = TeamMember.query.filter_by(team_id=team.id).all()
    member_list = [_serialize_member(member) for member in members]

    return jsonify({
        'team': {
            'id': team.code,
            'name': team.name,
            'description': team.description,
            'owner_id': team.owner_id,
            'created_at': team.created_at.isoformat() if team.created_at else None,
            'members': member_list,
            'current_user_role': team_member.role
        }
    }), HTTP_OK


# 4. 添加团队成员（只有Owner可以）
@teams_bp.route('/<team_code>/members', methods=['POST'])
@jwt_required()
def add_team_member(team_code):
    """Owner添加新成员到团队"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    data = request.get_json() or {}
    if not data:
        return _error('user_id or username is required', HTTP_BAD_REQUEST)

    # 支持通过 user_id 或 username 添加
    if data.get('user_id'):
        try:
            user = db.session.get(User, int(data['user_id']))
        except (TypeError, ValueError):
            return _error('user_id must be an integer', HTTP_BAD_REQUEST)
    elif data.get('username'):
        username = str(data['username']).strip()
        user = User.query.filter_by(username=username).first()
    else:
        return _error('user_id or username is required', HTTP_BAD_REQUEST)

    if not user:
        return _error('User not found', HTTP_NOT_FOUND)

    existing_member = TeamMember.query.filter_by(team_id=team.id, user_id=user.id).first()
    if existing_member:
        return _error('User is already a member of this team', HTTP_BAD_REQUEST)

    new_member = TeamMember(
        team_id=team.id,
        user_id=user.id,
        role=TeamRole.MEMBER.value
    )

    try:
        db.session.add(new_member)
        db.session.commit()

        return jsonify({
            'message': 'Member added successfully',
            'member': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': TeamRole.MEMBER.value
            }
        }), HTTP_CREATED

    except IntegrityError:
        db.session.rollback()
        return _error('Failed to add member', HTTP_SERVER_ERROR)


# 5. 修改成员角色（Owner可以设置Admin/Member）
@teams_bp.route('/<team_code>/members/<int:user_id>/role', methods=['PUT'])
@jwt_required()
def update_member_role(team_code, user_id):
    """Owner设置或修改成员角色（admin/member）"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    if user_id == current_user_id:
        return _error('Cannot modify your own role', HTTP_BAD_REQUEST)

    data = request.get_json() or {}
    if not data or not data.get('role'):
        return _error('role is required', HTTP_BAD_REQUEST)

    new_role = _normalize_role(data['role'])
    if not new_role:
        return _error('Invalid role. Must be "admin" or "member"', HTTP_BAD_REQUEST)

    team_member = TeamMember.query.filter_by(team_id=team.id, user_id=user_id).first()
    if not team_member:
        return _error('User is not a member of this team', HTTP_NOT_FOUND)

    if team_member.role == TeamRole.OWNER.value:
        return _error('Cannot modify owner role', HTTP_BAD_REQUEST)

    team_member.role = new_role

    try:
        db.session.commit()
        return jsonify({
            'message': f'Member role updated to {new_role} successfully',
            'user_id': user_id,
            'new_role': new_role
        }), HTTP_OK

    except Exception:
        db.session.rollback()
        return _error('Failed to update role', HTTP_SERVER_ERROR)


# 5.5. 转让 Owner 权限（仅当前 Owner 可操作）
@teams_bp.route('/<team_code>/transfer', methods=['PUT'])
@jwt_required()
def transfer_ownership(team_code):
    """Owner 将所有权转让给团队成员，自身降级为 Admin"""
    current_user_id = _current_user_id()

    team, current_member, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    data = request.get_json() or {}
    if not data or not data.get('user_id'):
        return _error('user_id is required', HTTP_BAD_REQUEST)

    try:
        new_owner_id = int(data['user_id'])
    except (TypeError, ValueError):
        return _error('user_id must be an integer', HTTP_BAD_REQUEST)

    if new_owner_id == current_user_id:
        return _error('Cannot transfer ownership to yourself', HTTP_BAD_REQUEST)

    target_member = TeamMember.query.filter_by(team_id=team.id, user_id=new_owner_id).first()
    if not target_member:
        return _error('User is not a member of this team', HTTP_NOT_FOUND)

    existing_owners = TeamMember.query.filter_by(team_id=team.id, role=TeamRole.OWNER.value).all()
    if len(existing_owners) > 1 or (len(existing_owners) == 1 and existing_owners[0].user_id != current_user_id):
        return _error('Ownership transfer failed: inconsistent owner state', HTTP_BAD_REQUEST)

    current_member.role = TeamRole.ADMIN.value
    target_member.role = TeamRole.OWNER.value
    team.owner_id = new_owner_id

    try:
        db.session.commit()
        return jsonify({
            'message': 'Ownership transferred successfully',
            'previous_owner': {
                'user_id': current_user_id,
                'new_role': TeamRole.ADMIN.value
            },
            'new_owner': {
                'user_id': new_owner_id,
                'new_role': TeamRole.OWNER.value
            }
        }), HTTP_OK

    except Exception:
        db.session.rollback()
        return _error('Failed to transfer ownership', HTTP_SERVER_ERROR)


# 6. 移除团队成员（Owner可以移除成员）
@teams_bp.route('/<team_code>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
def remove_team_member(team_code, user_id):
    current_user_id = _current_user_id()
    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)
    
    if user_id == current_user_id:
        return _error('不能移出自己', HTTP_BAD_REQUEST)
    
    team_member = TeamMember.query.filter_by(team_id=team.id, user_id=user_id, is_active=True).first()
    if not team_member:
        return _error('用户不是团队成员', HTTP_NOT_FOUND)
    
    if team_member.role == TeamRole.OWNER.value:
        return _error('不能移出团队所有者', HTTP_BAD_REQUEST)
    
    # 处理任务转交
    task_handling = TaskService.handle_member_leave_team(team.id, user_id)
    
    team_member.is_active = False
    team_member.left_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'message': '成员已移除', 'task_handling': task_handling}), HTTP_OK

# 7. 退出团队（成员主动退出）
@teams_bp.route('/<team_code>/leave', methods=['POST'])
@jwt_required()
def leave_team(team_code):
    current_user_id = _current_user_id()
    team, team_member, error = _get_team_from_code(team_code, current_user_id)
    if error:
        return _error(error, HTTP_FORBIDDEN if team else HTTP_NOT_FOUND)
    
    if team_member.role == TeamRole.OWNER.value:
        return _error('Owner 不能直接退出，请使用转让接口', HTTP_BAD_REQUEST)
    
    task_handling = TaskService.handle_member_leave_team(team.id, current_user_id)
    
    team_member.is_active = False
    team_member.left_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'message': '已退出团队', 'task_handling': task_handling}), HTTP_OK

# 8. 删除团队（只有Owner可以）
@teams_bp.route('/<team_code>', methods=['DELETE'])
@jwt_required()
def delete_team(team_code):
    """Owner删除整个团队"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    try:
        db.session.delete(team)
        db.session.commit()
        return jsonify({'message': 'Team deleted successfully'}), HTTP_OK

    except Exception:
        db.session.rollback()
        return _error('Failed to delete team', HTTP_SERVER_ERROR)


# 9. 获取可添加的成员列表（搜索非团队成员的用户）
@teams_bp.route('/<team_code>/available-members', methods=['GET'])
@jwt_required()
def get_available_members(team_code):
    """获取可以添加到团队的用户列表（非当前团队成员）"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    current_members = TeamMember.query.filter_by(team_id=team.id).all()
    member_ids = [member.user_id for member in current_members]

    search = request.args.get('search', '')

    query = User.query.filter(User.id.notin_(member_ids))
    if search:
        query = query.filter(
            or_(
                User.username.contains(search),
                User.email.contains(search)
            )
        )

    users = query.limit(20).all()

    return jsonify({
        'users': [{
            'id': user.id,
            'username': user.username,
            'email': user.email
        } for user in users]
    }), HTTP_OK



# 10. 获取团队标签列表 (Member, Admin, Owner 均可)
@teams_bp.route('/<team_code>/tags', methods=['GET'])
@jwt_required()
def get_team_tags_route(team_code):
    current_user_id = _current_user_id()
    team, error = resolve_team_by_code(team_code)
    if error:
        return _error(error, HTTP_NOT_FOUND)

    try:
        tags = TagService.get_team_tags(team.id, current_user_id)
        return jsonify([t.to_dict() for t in tags]), HTTP_OK
    except PermissionError as e:
        return _error(str(e), HTTP_FORBIDDEN)

# 11. 创建团队标签 (仅 Owner)
@teams_bp.route('/<team_code>/tags', methods=['POST'])
@jwt_required()
def create_team_tag_route(team_code):
    current_user_id = _current_user_id()
    team, error = resolve_team_by_code(team_code)
    if error:
        return _error(error, HTTP_NOT_FOUND)

    data = request.get_json() or {}
    try:
        new_tag = TagService.create_tag(current_user_id, data, team_id=team.id)
        return jsonify(new_tag.to_dict()), HTTP_CREATED
    except PermissionError as e:
        return _error(str(e), HTTP_FORBIDDEN)
    except ValueError as e:
        return _error(str(e), HTTP_BAD_REQUEST)

# 12. 修改团队标签 (仅 Owner)
@teams_bp.route('/<team_code>/tags/<int:tag_id>', methods=['PUT'])
@jwt_required()
def update_team_tag_route(team_code, tag_id):
    current_user_id = _current_user_id()
    team, error = resolve_team_by_code(team_code)
    if error:
        return _error(error, HTTP_NOT_FOUND)

    data = request.get_json() or {}
    try:
        updated_tag = TagService.update_tag(tag_id, current_user_id, data, team_id=team.id)
        return jsonify(updated_tag.to_dict()), HTTP_OK
    except PermissionError as e:
        return _error(str(e), HTTP_FORBIDDEN)
    except ValueError as e:
        return _error(str(e), HTTP_BAD_REQUEST)

# 13. 删除团队标签 (仅 Owner)
@teams_bp.route('/<team_code>/tags/<int:tag_id>', methods=['DELETE'])
@jwt_required()
def delete_team_tag_route(team_code, tag_id):
    current_user_id = _current_user_id()
    team, error = resolve_team_by_code(team_code)
    if error:
        return _error(error, HTTP_NOT_FOUND)

    try:
        TagService.delete_tag(tag_id, current_user_id, team_id=team.id)
        return jsonify({'message': '团队标签已删除'}), HTTP_OK
    except PermissionError as e:
        return _error(str(e), HTTP_FORBIDDEN)
    except ValueError as e:
        return _error(str(e), HTTP_BAD_REQUEST)



@teams_bp.route('/<team_code>/leave-with-transfer', methods=['POST'])
@jwt_required()
def owner_leave_with_transfer(team_code):
    """Owner 离开团队，可指定继任者，否则系统自动指定副 Owner"""
    current_user_id = _current_user_id()

    team, team_member, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    data = request.get_json() or {}
    successor_id = data.get('successor_id')
    
    # 处理该成员负责的任务
    task_handling = TaskService.handle_member_leave_team(team.id, current_user_id, is_owner_leaving=True)
    
    if successor_id:
        # 指定继任者
        try:
            successor_id = int(successor_id)
        except (TypeError, ValueError):
            return _error('successor_id must be an integer', HTTP_BAD_REQUEST)
        
        successor = TeamMember.query.filter_by(
            team_id=team.id, user_id=successor_id, is_active=True
        ).first()
        
        if not successor:
            return _error('继任者必须是团队的有效成员', HTTP_BAD_REQUEST)
        
        # 继任者成为新 Owner
        successor.role = TeamRole.OWNER.value
        team.owner_id = successor_id
        
        # 原 Owner 降级或离开
        team_member.is_active = False
        team_member.left_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Owner 已成功转让并离开团队',
            'successor_id': successor_id,
            'task_handling': task_handling
        }), HTTP_OK
    
    else:
        # 未指定继任者，系统自动指定副 Owner
        deputy_id = team.deputy_owner_id
        
        if deputy_id:
            # 有副 Owner，直接晋升
            deputy_member = TeamMember.query.filter_by(
                team_id=team.id, user_id=deputy_id, is_active=True
            ).first()
            
            if deputy_member:
                deputy_member.role = TeamRole.OWNER.value
                team.owner_id = deputy_id
                
                # 原 Owner 离开
                team_member.is_active = False
                team_member.left_at = datetime.utcnow()
                
                db.session.commit()
                
                return jsonify({
                    'message': '系统已自动指定副 Owner 为新 Owner',
                    'successor_id': deputy_id,
                    'is_system_assigned': True,
                    'task_handling': task_handling
                }), HTTP_OK
        
        # 没有副 Owner，从 Admin 中选择
        admins = TeamMember.query.filter_by(
            team_id=team.id, is_active=True, role=TeamRole.ADMIN.value
        ).all()
        
        if admins:
            # 选择第一个 Admin 作为新 Owner
            new_owner = admins[0]
            new_owner.role = TeamRole.OWNER.value
            team.owner_id = new_owner.user_id
            
            team_member.is_active = False
            team_member.left_at = datetime.utcnow()
            
            db.session.commit()
            
            return jsonify({
                'message': f'系统已自动指定 Admin "{new_owner.user.username}" 为新 Owner',
                'successor_id': new_owner.user_id,
                'is_system_assigned': True,
                'task_handling': task_handling
            }), HTTP_OK
        
        # 没有任何可用的继任者，团队进入无 Owner 状态
        # 标记团队为不活跃
        team.is_active = False
        team_member.is_active = False
        team_member.left_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'message': '团队已无有效 Owner，团队已被冻结',
            'is_frozen': True,
            'task_handling': task_handling
        }), HTTP_OK


# 新增：设置副 Owner 接口
@teams_bp.route('/<team_code>/deputy-owner', methods=['PUT'])
@jwt_required()
def set_deputy_owner(team_code):
    """Owner 设置副 Owner（可以是 Admin 或 Member）"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)

    data = request.get_json() or {}
    deputy_id = data.get('deputy_owner_id')
    
    if not deputy_id:
        return _error('deputy_owner_id is required', HTTP_BAD_REQUEST)
    
    try:
        deputy_id = int(deputy_id)
    except (TypeError, ValueError):
        return _error('deputy_owner_id must be an integer', HTTP_BAD_REQUEST)
    
    if deputy_id == current_user_id:
        return _error('不能将自己设为副 Owner', HTTP_BAD_REQUEST)
    
    deputy = TeamMember.query.filter_by(team_id=team.id, user_id=deputy_id, is_active=True).first()
    if not deputy:
        return _error('目标用户不是团队有效成员', HTTP_NOT_FOUND)
    
    team.deputy_owner_id = deputy_id
    
    db.session.commit()
    
    return jsonify({
        'message': f'已设置 {deputy.user.username} 为副 Owner',
        'deputy_owner_id': deputy_id,
        'deputy_owner_name': deputy.user.username
    }), HTTP_OK


# 新增：获取副 Owner
@teams_bp.route('/<team_code>/deputy-owner', methods=['GET'])
@jwt_required()
def get_deputy_owner(team_code):
    """获取团队副 Owner"""
    current_user_id = _current_user_id()
    
    team, _, error = _get_team_from_code(team_code, current_user_id)
    if error:
        return _error(error, HTTP_FORBIDDEN if team else HTTP_NOT_FOUND)
    
    deputy = None
    if team.deputy_owner_id:
        deputy_user = User.query.get(team.deputy_owner_id)
        if deputy_user:
            deputy = {
                'id': deputy_user.id,
                'username': deputy_user.username,
                'nickname': deputy_user.nickname
            }
    
    return jsonify({'deputy_owner': deputy}), HTTP_OK


# 新增：移除副 Owner
@teams_bp.route('/<team_code>/deputy-owner', methods=['DELETE'])
@jwt_required()
def remove_deputy_owner(team_code):
    """移除副 Owner"""
    current_user_id = _current_user_id()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)
    
    team.deputy_owner_id = None
    db.session.commit()
    
    return jsonify({'message': '副 Owner 已移除'}), HTTP_OK

# 新增解散团队接口
@teams_bp.route('/<team_code>/dissolve', methods=['DELETE'])
@jwt_required()
def dissolve_team(team_code):
    current_user_id = _current_user_id()
    team, _, error = _get_team_from_code(team_code, current_user_id, required_role=TeamRole.OWNER.value)
    if error:
        return _error(error, HTTP_FORBIDDEN)
    
    task_conversion = TaskService.handle_team_dissolution(team.id, current_user_id)
    
    team.is_active = False
    TeamMember.query.filter_by(team_id=team.id, is_active=True).update({'is_active': False, 'left_at': datetime.utcnow()})
    db.session.commit()
    
    return jsonify({'message': '团队已解散', 'task_conversion': task_conversion}), HTTP_OK