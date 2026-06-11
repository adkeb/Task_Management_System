from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from services.team_service import TeamService, TeamServiceError
from utils.constants import HTTP_BAD_REQUEST, HTTP_FORBIDDEN


teams_bp = Blueprint("teams", __name__, url_prefix="/api/teams")


def _current_user_id():
    return int(get_jwt_identity())


def _error(message, status_code):
    return jsonify({"error": message, "message": message}), status_code


def _json_body():
    return request.get_json(silent=True) or {}


def _service_response(operation):
    try:
        payload, status_code = operation()
    except TeamServiceError as error:
        return _error(error.message, error.status_code)
    except PermissionError as error:
        return _error(str(error), HTTP_FORBIDDEN)
    except ValueError as error:
        return _error(str(error), HTTP_BAD_REQUEST)
    return jsonify(payload), status_code


@teams_bp.route("", methods=["POST"])
@jwt_required()
def create_team():
    return _service_response(
        lambda: TeamService.create_team(_current_user_id(), _json_body())
    )


@teams_bp.route("", methods=["GET"])
@jwt_required()
def get_user_teams():
    return _service_response(lambda: TeamService.list_user_teams(_current_user_id()))


@teams_bp.route("/<team_code>", methods=["GET"])
@jwt_required()
def get_team_details(team_code):
    return _service_response(
        lambda: TeamService.get_team_details(team_code, _current_user_id())
    )


@teams_bp.route("/<team_code>/members", methods=["POST"])
@jwt_required()
def add_team_member(team_code):
    return _service_response(
        lambda: TeamService.add_member(
            team_code,
            _current_user_id(),
            _json_body(),
        )
    )


@teams_bp.route("/<team_code>/members/<int:user_id>/role", methods=["PUT"])
@jwt_required()
def update_member_role(team_code, user_id):
    return _service_response(
        lambda: TeamService.update_member_role(
            team_code,
            _current_user_id(),
            user_id,
            _json_body(),
        )
    )


@teams_bp.route("/<team_code>/transfer", methods=["PUT"])
@jwt_required()
def transfer_ownership(team_code):
    return _service_response(
        lambda: TeamService.transfer_ownership(
            team_code,
            _current_user_id(),
            _json_body(),
        )
    )


@teams_bp.route("/<team_code>/members/<int:user_id>", methods=["DELETE"])
@jwt_required()
def remove_team_member(team_code, user_id):
    return _service_response(
        lambda: TeamService.remove_member(team_code, _current_user_id(), user_id)
    )


@teams_bp.route("/<team_code>/leave", methods=["POST"])
@jwt_required()
def leave_team(team_code):
    return _service_response(lambda: TeamService.leave_team(team_code, _current_user_id()))


@teams_bp.route("/<team_code>", methods=["DELETE"])
@jwt_required()
def delete_team(team_code):
    return jsonify({"error": "Team deletion deprecated. Use dissolve instead."}), 410


@teams_bp.route("/<team_code>/available-members", methods=["GET"])
@jwt_required()
def get_available_members(team_code):
    return _service_response(
        lambda: TeamService.list_available_members(
            team_code,
            _current_user_id(),
            request.args.get("search", ""),
        )
    )


@teams_bp.route("/<team_code>/tags", methods=["GET"])
@jwt_required()
def get_team_tags_route(team_code):
    return _service_response(
        lambda: TeamService.get_team_tags(team_code, _current_user_id())
    )


@teams_bp.route("/<team_code>/tags", methods=["POST"])
@jwt_required()
def create_team_tag_route(team_code):
    return _service_response(
        lambda: TeamService.create_team_tag(
            team_code,
            _current_user_id(),
            _json_body(),
        )
    )


@teams_bp.route("/<team_code>/tags/<int:tag_id>", methods=["PUT"])
@jwt_required()
def update_team_tag_route(team_code, tag_id):
    return _service_response(
        lambda: TeamService.update_team_tag(
            team_code,
            _current_user_id(),
            tag_id,
            _json_body(),
        )
    )


@teams_bp.route("/<team_code>/tags/<int:tag_id>", methods=["DELETE"])
@jwt_required()
def delete_team_tag_route(team_code, tag_id):
    return _service_response(
        lambda: TeamService.delete_team_tag(team_code, _current_user_id(), tag_id)
    )


@teams_bp.route("/<team_code>/leave-with-transfer", methods=["POST"])
@jwt_required()
def owner_leave_with_transfer(team_code):
    data = _json_body()
    return _service_response(
        lambda: TeamService.owner_leave_with_transfer(
            team_code,
            _current_user_id(),
            data.get("successor_id"),
        )
    )


@teams_bp.route("/<team_code>/deputy-owner", methods=["PUT"])
@jwt_required()
def set_deputy_owner(team_code):
    data = _json_body()
    return _service_response(
        lambda: TeamService.set_deputy_owner(
            team_code,
            _current_user_id(),
            data.get("deputy_owner_id"),
        )
    )


@teams_bp.route("/<team_code>/deputy-owner", methods=["GET"])
@jwt_required()
def get_deputy_owner(team_code):
    return _service_response(
        lambda: TeamService.get_deputy_owner(team_code, _current_user_id())
    )


@teams_bp.route("/<team_code>/deputy-owner", methods=["DELETE"])
@jwt_required()
def remove_deputy_owner(team_code):
    return _service_response(
        lambda: TeamService.remove_deputy_owner(team_code, _current_user_id())
    )


@teams_bp.route("/<team_code>/dissolve", methods=["DELETE"])
@jwt_required()
def dissolve_team(team_code):
    return _service_response(
        lambda: TeamService.dissolve_team(team_code, _current_user_id())
    )
