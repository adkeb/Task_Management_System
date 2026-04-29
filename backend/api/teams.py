import random
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.database import db
from db.models import User, Team, TeamMember
from sqlalchemy.exc import IntegrityError

teams_bp = Blueprint('teams', __name__, url_prefix='/api/teams')


def generate_team_code():
    """生成 7 位不重复的团队编号"""
    while True:
        code = str(random.randint(1000000, 9999999))
        if not Team.query.filter_by(code=code).first():
            return code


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

    if required_role == 'owner' and team_member.role != 'owner':
        return None, "Only team owner can perform this action"

    if required_role == 'admin' and team_member.role not in ['owner', 'admin']:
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
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not data or not data.get('name'):
        return jsonify({'error': 'Team name is required'}), 400

    team = Team(
        name=data['name'],
        description=data.get('description', ''),
        owner_id=current_user_id,
        code=generate_team_code()
    )

    try:
        db.session.add(team)
        db.session.flush()

        team_member = TeamMember(
            team_id=team.id,
            user_id=current_user_id,
            role='owner'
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
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Failed to create team'}), 500


# 2. 获取用户的所有团队
@teams_bp.route('', methods=['GET'])
@jwt_required()
def get_user_teams():
    """获取当前用户加入的所有团队"""
    current_user_id = get_jwt_identity()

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

    return jsonify({'teams': teams}), 200


# 3. 获取团队详情和成员列表
@teams_bp.route('/<team_code>', methods=['GET'])
@jwt_required()
def get_team_details(team_code):
    """获取团队详情和成员列表"""
    current_user_id = get_jwt_identity()

    team, team_member, error = _get_team_from_code(team_code, current_user_id)
    if error:
        return jsonify({'error': error}), 403 if team else 404

    members = TeamMember.query.filter_by(team_id=team.id).all()
    member_list = []
    for member in members:
        user = member.user
        member_list.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': member.role,
            'joined_at': member.joined_at.isoformat() if member.joined_at else None
        })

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
    }), 200


# 4. 添加团队成员（只有Owner可以）
@teams_bp.route('/<team_code>/members', methods=['POST'])
@jwt_required()
def add_team_member(team_code):
    """Owner添加新成员到团队"""
    current_user_id = get_jwt_identity()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    data = request.get_json()
    if not data or not data.get('user_id'):
        return jsonify({'error': 'user_id is required'}), 400

    user_id_to_add = data['user_id']

    user = User.query.get(user_id_to_add)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    existing_member = TeamMember.query.filter_by(team_id=team.id, user_id=user_id_to_add).first()
    if existing_member:
        return jsonify({'error': 'User is already a member of this team'}), 400

    new_member = TeamMember(
        team_id=team.id,
        user_id=user_id_to_add,
        role='member'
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
                'role': 'member'
            }
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Failed to add member'}), 500


# 5. 修改成员角色（Owner可以设置Admin/Member）
@teams_bp.route('/<team_code>/members/<int:user_id>/role', methods=['PUT'])
@jwt_required()
def update_member_role(team_code, user_id):
    """Owner设置或修改成员角色（admin/member）"""
    current_user_id = get_jwt_identity()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    if user_id == current_user_id:
        return jsonify({'error': 'Cannot modify your own role'}), 400

    data = request.get_json()
    if not data or not data.get('role'):
        return jsonify({'error': 'role is required'}), 400

    new_role = data['role']
    if new_role not in ['admin', 'member']:
        return jsonify({'error': 'Invalid role. Must be "admin" or "member"'}), 400

    team_member = TeamMember.query.filter_by(team_id=team.id, user_id=user_id).first()
    if not team_member:
        return jsonify({'error': 'User is not a member of this team'}), 404

    if team_member.role == 'owner':
        return jsonify({'error': 'Cannot modify owner role'}), 400

    team_member.role = new_role

    try:
        db.session.commit()
        return jsonify({
            'message': f'Member role updated to {new_role} successfully',
            'user_id': user_id,
            'new_role': new_role
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Failed to update role'}), 500


# 5.5. 转让 Owner 权限（仅当前 Owner 可操作）
@teams_bp.route('/<team_code>/transfer', methods=['PUT'])
@jwt_required()
def transfer_ownership(team_code):
    """Owner 将所有权转让给团队成员，自身降级为 Admin"""
    current_user_id = get_jwt_identity()

    team, current_member, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    data = request.get_json()
    if not data or not data.get('user_id'):
        return jsonify({'error': 'user_id is required'}), 400

    new_owner_id = data['user_id']

    if new_owner_id == current_user_id:
        return jsonify({'error': 'Cannot transfer ownership to yourself'}), 400

    target_member = TeamMember.query.filter_by(team_id=team.id, user_id=new_owner_id).first()
    if not target_member:
        return jsonify({'error': 'User is not a member of this team'}), 404

    existing_owners = TeamMember.query.filter_by(team_id=team.id, role='owner').all()
    if len(existing_owners) > 1 or (len(existing_owners) == 1 and existing_owners[0].user_id != current_user_id):
        return jsonify({'error': 'Ownership transfer failed: inconsistent owner state'}), 400

    current_member.role = 'admin'
    target_member.role = 'owner'

    try:
        db.session.commit()
        return jsonify({
            'message': 'Ownership transferred successfully',
            'previous_owner': {
                'user_id': current_user_id,
                'new_role': 'admin'
            },
            'new_owner': {
                'user_id': new_owner_id,
                'new_role': 'owner'
            }
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Failed to transfer ownership'}), 500


# 6. 移除团队成员（Owner可以移除成员）
@teams_bp.route('/<team_code>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
def remove_team_member(team_code, user_id):
    """Owner移除团队成员"""
    current_user_id = get_jwt_identity()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    if user_id == current_user_id:
        return jsonify({'error': 'Cannot remove yourself from the team'}), 400

    team_member = TeamMember.query.filter_by(team_id=team.id, user_id=user_id).first()
    if not team_member:
        return jsonify({'error': 'User is not a member of this team'}), 404

    if team_member.role == 'owner':
        return jsonify({'error': 'Cannot remove team owner'}), 400

    try:
        db.session.delete(team_member)
        db.session.commit()

        return jsonify({'message': 'Member removed successfully'}), 200

    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Failed to remove member'}), 500


# 7. 退出团队（成员主动退出）
@teams_bp.route('/<team_code>/leave', methods=['POST'])
@jwt_required()
def leave_team(team_code):
    """成员主动退出团队"""
    current_user_id = get_jwt_identity()

    team, team_member, error = _get_team_from_code(team_code, current_user_id)
    if error:
        return jsonify({'error': error}), 404

    if team_member.role == 'owner':
        return jsonify({'error': 'Owner cannot leave. Transfer ownership or delete team first'}), 400

    try:
        db.session.delete(team_member)
        db.session.commit()
        return jsonify({'message': 'Left team successfully'}), 200

    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Failed to leave team'}), 500


# 8. 删除团队（只有Owner可以）
@teams_bp.route('/<team_code>', methods=['DELETE'])
@jwt_required()
def delete_team(team_code):
    """Owner删除整个团队"""
    current_user_id = get_jwt_identity()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    try:
        db.session.delete(team)
        db.session.commit()
        return jsonify({'message': 'Team deleted successfully'}), 200

    except Exception:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete team'}), 500


# 9. 获取可添加的成员列表（搜索非团队成员的用户）
@teams_bp.route('/<team_code>/available-members', methods=['GET'])
@jwt_required()
def get_available_members(team_code):
    """获取可以添加到团队的用户列表（非当前团队成员）"""
    current_user_id = get_jwt_identity()

    team, _, error = _get_team_from_code(team_code, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    current_members = TeamMember.query.filter_by(team_id=team.id).all()
    member_ids = [member.user_id for member in current_members]

    search = request.args.get('search', '')

    query = User.query.filter(User.id.notin_(member_ids))
    if search:
        query = query.filter(
            db.or_(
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
    }), 200
