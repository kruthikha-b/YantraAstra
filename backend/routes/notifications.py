"""
YANTRAASTRA Notification Routes Blueprint
"""

from flask import Blueprint, request, jsonify
from backend.services.notification_service import NotificationService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.errors.handlers import BadRequestError
from backend.utils.pagination import paginate_query

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("/notifications", methods=["GET"])
@require_auth
def list_notifications():
    channel = request.args.get("channel")
    state = request.args.get("state")
    alert_id = request.args.get("alert_id", type=int)

    query = NotificationService.get_notifications_query(channel=channel, state=state, alert_id=alert_id)
    res = paginate_query(query)
    return jsonify(res), 200


@notifications_bp.route("/notifications", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def create_notification():
    data = request.get_json(silent=True)
    if not data or "channel" not in data or "recipient" not in data or "message" not in data:
        raise BadRequestError("'channel', 'recipient', and 'message' are required.")

    notif = NotificationService.create_notification(
        channel=data["channel"],
        recipient=data["recipient"],
        message=data["message"],
        alert_id=data.get("alert_id"),
        user_id=data.get("user_id"),
    )
    return jsonify({"notification": notif.to_dict()}), 201
