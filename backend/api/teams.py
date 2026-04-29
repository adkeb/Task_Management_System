from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.database import db
from db.models import User, Team, TeamMember
from sqlalchemy.exc import IntegrityError

teams_bp = Blueprint('teams', __name__, url_prefix='/api/teams')


# 辅助函数：检查用户权限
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


# 1. 创建团队
@teams_bp.route('', methods=['POST'])
@jwt_required()
def create_team():
    """创建团队，创建者自动成为Owner"""
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': 'Team name is required'}), 400
    
    # 创建团队
    team = Team(
        name=data['name'],
        description=data.get('description', ''),
        owner_id=current_user_id
    )
    
    try:
        db.session.add(team)
        db.session.flush()  # 获取team.id
        
        # 创建团队所有者记录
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
                'id': team.id,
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
            'id': team.id,
            'name': team.name,
            'description': team.description,
            'role': membership.role,
            'created_at': team.created_at.isoformat() if team.created_at else None,
            'member_count': TeamMember.query.filter_by(team_id=team.id).count()
        })
    
    return jsonify({'teams': teams}), 200


# 3. 获取团队详情和成员列表
@teams_bp.route('/<int:team_id>', methods=['GET'])
@jwt_required()
def get_team_details(team_id):
    """获取团队详情和成员列表"""
    current_user_id = get_jwt_identity()
    
    # 检查用户是否是团队成员
    team_member, error = check_team_permission(team_id, current_user_id)
    if error:
        return jsonify({'error': error}), 403
    
    team = Team.query.get(team_id)
    if not team:
        return jsonify({'error': 'Team not found'}), 404
    
    # 获取所有成员
    members = TeamMember.query.filter_by(team_id=team_id).all()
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
            'id': team.id,
            'name': team.name,
            'description': team.description,
            'owner_id': team.owner_id,
            'created_at': team.created_at.isoformat() if team.created_at else None,
            'members': member_list,
            'current_user_role': team_member.role
        }
    }), 200


# 4. 添加团队成员（只有Owner可以）
@teams_bp.route('/<int:team_id>/members', methods=['POST'])
@jwt_required()
def add_team_member(team_id):
    """Owner添加新成员到团队"""
    current_user_id = get_jwt_identity()
    
    # 检查权限（需要Owner）
    _, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403
    
    data = request.get_json()
    if not data or not data.get('user_id'):
        return jsonify({'error': 'user_id is required'}), 400
    
    user_id_to_add = data['user_id']
    
    # 检查用户是否存在
    user = User.query.get(user_id_to_add)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # 检查用户是否已经在团队中
    existing_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id_to_add).first()
    if existing_member:
        return jsonify({'error': 'User is already a member of this team'}), 400
    
    # 添加新成员（角色默认为member）
    new_member = TeamMember(
        team_id=team_id,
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
@teams_bp.route('/<int:team_id>/members/<int:user_id>/role', methods=['PUT'])
@jwt_required()
def update_member_role(team_id, user_id):
    """Owner设置或修改成员角色（admin/member）"""
    current_user_id = get_jwt_identity()
    
    # 检查权限（需要Owner）
    _, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403
    
    # 不能修改自己的角色
    if user_id == current_user_id:
        return jsonify({'error': 'Cannot modify your own role'}), 400
    
    data = request.get_json()
    if not data or not data.get('role'):
        return jsonify({'error': 'role is required'}), 400
    
    new_role = data['role']
    if new_role not in ['admin', 'member']:
        return jsonify({'error': 'Invalid role. Must be "admin" or "member"'}), 400
    
    # 查找团队成员
    team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
    if not team_member:
        return jsonify({'error': 'User is not a member of this team'}), 404
    
    # 不能修改owner的角色
    if team_member.role == 'owner':
        return jsonify({'error': 'Cannot modify owner role'}), 400
    
    # 更新角色
    team_member.role = new_role
    
    try:
        db.session.commit()
        return jsonify({
            'message': f'Member role updated to {new_role} successfully',
            'user_id': user_id,
            'new_role': new_role
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update role'}), 500


# 5.5. 转让 Owner 权限（仅当前 Owner 可操作）
@teams_bp.route('/<int:team_id>/transfer', methods=['PUT'])
@jwt_required()
def transfer_ownership(team_id):
    """Owner 将所有权转让给团队成员，自身降级为 Admin"""
    current_user_id = get_jwt_identity()

    # 检查当前用户是否为 Owner
    current_member, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403

    data = request.get_json()
    if not data or not data.get('user_id'):
        return jsonify({'error': 'user_id is required'}), 400

    new_owner_id = data['user_id']

    # 不能转让给自己
    if new_owner_id == current_user_id:
        return jsonify({'error': 'Cannot transfer ownership to yourself'}), 400

    # 查找目标成员
    target_member = TeamMember.query.filter_by(team_id=team_id, user_id=new_owner_id).first()
    if not target_member:
        return jsonify({'error': 'User is not a member of this team'}), 404

    # 确保团队中只有一个 Owner（当前 Owner 即自己）
    existing_owners = TeamMember.query.filter_by(team_id=team_id, role='owner').all()
    if len(existing_owners) > 1 or (len(existing_owners) == 1 and existing_owners[0].user_id != current_user_id):
        return jsonify({'error': 'Ownership transfer failed: inconsistent owner state'}), 400

    # 执行转让：原 Owner 降级为 Admin，目标成员升级为 Owner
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

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to transfer ownership'}), 500


# 6. 移除团队成员（Owner可以移除成员）
@teams_bp.route('/<int:team_id>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
def remove_team_member(team_id, user_id):
    """Owner移除团队成员"""
    current_user_id = get_jwt_identity()
    
    # 检查权限（需要Owner）
    _, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403
    
    # 不能移除自己
    if user_id == current_user_id:
        return jsonify({'error': 'Cannot remove yourself from the team'}), 400
    
    # 查找团队成员
    team_member = TeamMember.query.filter_by(team_id=team_id, user_id=user_id).first()
    if not team_member:
        return jsonify({'error': 'User is not a member of this team'}), 404
    
    # 不能移除owner
    if team_member.role == 'owner':
        return jsonify({'error': 'Cannot remove team owner'}), 400
    
    try:
        db.session.delete(team_member)
        db.session.commit()
        
        return jsonify({'message': 'Member removed successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to remove member'}), 500


# 7. 退出团队（成员主动退出）
@teams_bp.route('/<int:team_id>/leave', methods=['POST'])
@jwt_required()
def leave_team(team_id):
    """成员主动退出团队"""
    current_user_id = get_jwt_identity()
    
    team_member = TeamMember.query.filter_by(team_id=team_id, user_id=current_user_id).first()
    if not team_member:
        return jsonify({'error': 'You are not a member of this team'}), 404
    
    # Owner不能退出，只能转让或删除团队
    if team_member.role == 'owner':
        return jsonify({'error': 'Owner cannot leave. Transfer ownership or delete team first'}), 400
    
    try:
        db.session.delete(team_member)
        db.session.commit()
        return jsonify({'message': 'Left team successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to leave team'}), 500


# 8. 删除团队（只有Owner可以）
@teams_bp.route('/<int:team_id>', methods=['DELETE'])
@jwt_required()
def delete_team(team_id):
    """Owner删除整个团队"""
    current_user_id = get_jwt_identity()
    
    # 检查权限（需要Owner）
    _, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403
    
    team = Team.query.get(team_id)
    if not team:
        return jsonify({'error': 'Team not found'}), 404
    
    try:
        # 删除团队（级联删除所有成员关系）
        db.session.delete(team)
        db.session.commit()
        return jsonify({'message': 'Team deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete team'}), 500


# 9. 获取可添加的成员列表（搜索非团队成员的用户）
@teams_bp.route('/<int:team_id>/available-members', methods=['GET'])
@jwt_required()
def get_available_members(team_id):
    """获取可以添加到团队的用户列表（非当前团队成员）"""
    current_user_id = get_jwt_identity()
    
    # 检查权限
    _, error = check_team_permission(team_id, current_user_id, required_role='owner')
    if error:
        return jsonify({'error': error}), 403
    
    # 获取当前团队的所有成员ID
    current_members = TeamMember.query.filter_by(team_id=team_id).all()
    member_ids = [member.user_id for member in current_members]
    
    # 搜索参数
    search = request.args.get('search', '')
    
    # 查询非团队成员的用户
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