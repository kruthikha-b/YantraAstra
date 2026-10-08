"""
YANTRAASTRA Authentication Routes Blueprint
"""

from flask import Blueprint, request, jsonify, g
from backend.services.auth_service import AuthService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role, User
from backend.errors.handlers import BadRequestError, ForbiddenError

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON.")
    email = data.get("email")
    password = data.get("password")
    res = AuthService.authenticate(email, password)
    return jsonify(res), 200


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON.")

    # Allow bootstrap registration if no users exist in system
    user_count = User.query.count()
    if user_count > 0:
        # Require ADMIN token
        token_str = request.headers.get("Authorization", "")
        if not token_str:
            raise ForbiddenError("Registration requires ADMIN authorization.")
        # Delegate check to require_roles
        @require_auth
        @require_roles(Role.ADMIN)
        def _check():
            pass
        _check()

    user = AuthService.register_user(
        company_id=data.get("company_id"),
        email=data.get("email"),
        password=data.get("password"),
        full_name=data.get("full_name"),
        role_name=data.get("role", Role.VIEWER if user_count > 0 else Role.ADMIN),
        plant_ids=data.get("plant_ids"),
    )
    return jsonify({"message": "User registered successfully.", "user": user.to_dict()}), 201


@auth_bp.route("/auth/me", methods=["GET"])
@require_auth
def get_current_user():
    return jsonify({"user": g.current_user.to_dict()}), 200
