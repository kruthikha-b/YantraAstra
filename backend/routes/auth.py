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

    token_str = request.headers.get("Authorization", "")
    user_count = User.query.count()

    # If ADMIN token is present, perform administrative user or company provisioning
    if token_str:
        @require_auth
        @require_roles(Role.ADMIN)
        def _check():
            pass
        _check()

        if data.get("company_name"):
            res = AuthService.register_company_account(
                company_name=data.get("company_name"),
                email=data.get("email"),
                password=data.get("password"),
                full_name=data.get("full_name"),
                plant_name=data.get("plant_name"),
                seed_starter_data=bool(data.get("seed_starter_data", False)),
            )
            return jsonify(res), 201

        target_company_id = int(data.get("company_id") or g.current_user.company_id)
        if target_company_id != g.current_user.company_id:
            raise ForbiddenError("Cannot provision users outside your organization.")

        user = AuthService.register_user(
            company_id=target_company_id,
            email=data.get("email"),
            password=data.get("password"),
            full_name=data.get("full_name"),
            role_name=data.get("role", Role.VIEWER),
            plant_ids=data.get("plant_ids"),
        )
        return jsonify({"message": "User registered successfully.", "user": user.to_dict()}), 201

    # Public self-service onboarding: creates a clean empty organization account
    res = AuthService.register_company_account(
        company_name=data.get("company_name") or f"{data.get('full_name', 'Industrial')}'s Enterprise",
        email=data.get("email"),
        password=data.get("password"),
        full_name=data.get("full_name"),
        plant_name=data.get("plant_name"),
        seed_starter_data=bool(data.get("seed_starter_data", False)),
    )
    return jsonify(res), 201


@auth_bp.route("/auth/me", methods=["GET"])
@require_auth
def get_current_user():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.route("/auth/me", methods=["PATCH"])
@require_auth
def update_current_user():
    """Allows authenticated user to update their phone_number, notification_preferences, and full_name."""
    from backend.extensions import db
    from backend.errors.handlers import BadRequestError
    data = request.get_json(silent=True) or {}
    user = g.current_user

    if "phone_number" in data:
        val = data["phone_number"]
        if val:
            cleaned = "".join(c for c in str(val) if c.isdigit() or c == "+")
            if len(cleaned) < 7:
                raise BadRequestError("Invalid phone number format. Must contain at least 7 digits.")
            user.phone_number = str(val).strip()
        else:
            user.phone_number = None

    if "notification_preferences" in data:
        user.notification_preferences = data["notification_preferences"]

    if "full_name" in data and data["full_name"]:
        user.full_name = str(data["full_name"]).strip()

    db.session.commit()
    return jsonify({
        "user": user.to_dict(),
        "message": "User profile and notification preferences successfully updated.",
    }), 200


@auth_bp.route("/auth/users", methods=["GET"])
@require_auth
def list_users():
    query = User.query.filter_by(company_id=g.current_user.company_id)
    users = query.order_by(User.created_at.asc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200
