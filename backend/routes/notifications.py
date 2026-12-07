"""
YANTRAASTRA Notification Routes Blueprint
Exposes In-App notification retrieval, status, admin test dispatch,
and read-state management scoped to tenant/user.
"""

from flask import Blueprint, request, jsonify, g
from backend.services.notification_service import NotificationService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.models.notification import Notification
from backend.errors.handlers import BadRequestError
from backend.utils.pagination import paginate_query

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("/notifications", methods=["GET"])
@require_auth
def list_notifications():
    channel = request.args.get("channel") or Notification.CHANNEL_IN_APP
    state = request.args.get("state")
    alert_id = request.args.get("alert_id", type=int)
    is_read_param = request.args.get("is_read")
    is_read = None
    if is_read_param is not None:
        is_read = is_read_param.lower() in ("true", "1", "yes")

    user_id = None
    if g.current_user.role.name not in (Role.ADMIN, Role.PLANT_MANAGER):
        user_id = g.current_user.id

    query = NotificationService.get_notifications_query(
        channel=channel,
        state=state,
        alert_id=alert_id,
        user_id=user_id,
        is_read=is_read,
        company_id=g.current_user.company_id,
    )
    res = paginate_query(query)
    return jsonify(res), 200


@notifications_bp.route("/notifications/provider-status", methods=["GET"])
@require_auth
def get_provider_status():
    """Returns operational configuration status of In-App notification delivery."""
    status_info = NotificationService.get_provider_status()
    return jsonify({"providers": status_info}), 200


@notifications_bp.route("/notifications/unread-count", methods=["GET"])
@require_auth
def get_unread_count():
    """Returns unread In-App notification count for the active session context."""
    user_id = None
    if g.current_user.role.name not in (Role.ADMIN, Role.PLANT_MANAGER):
        user_id = g.current_user.id
    count = NotificationService.get_unread_count(
        user_id=user_id,
        company_id=g.current_user.company_id,
    )
    return jsonify({"unread_count": count}), 200


@notifications_bp.route("/notifications/<int:notification_id>/read", methods=["PATCH"])
@require_auth
def mark_notification_read(notification_id: int):
    """Marks a single notification as read."""
    user_id = None
    if g.current_user.role.name not in (Role.ADMIN, Role.PLANT_MANAGER):
        user_id = g.current_user.id
    notif = NotificationService.mark_as_read(
        notification_id,
        user_id=user_id,
        company_id=g.current_user.company_id,
    )
    return jsonify({
        "notification": notif.to_dict(),
        "message": "Notification marked as read.",
    }), 200


@notifications_bp.route("/notifications/mark-all-read", methods=["POST"])
@require_auth
def mark_all_notifications_read():
    """Marks all pending unread In-App notifications as read."""
    user_id = None
    if g.current_user.role.name not in (Role.ADMIN, Role.PLANT_MANAGER):
        user_id = g.current_user.id
    count = NotificationService.mark_all_read(
        user_id=user_id,
        company_id=g.current_user.company_id,
    )
    return jsonify({
        "updated_count": count,
        "message": f"Successfully marked {count} notification(s) as read.",
    }), 200


@notifications_bp.route("/notifications/test", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN)
def send_test_notification():
    """Administrator-only endpoint to send a test In-App notification."""
    data = request.get_json(silent=True) or {}
    message = data.get("message") or "YANTRAASTRA System Test Notification: In-App notification feed is active."
    result = NotificationService.send_test_notification(
        channels=[Notification.CHANNEL_IN_APP],
        recipient_email=g.current_user.email,
        message=message,
        user_id=g.current_user.id,
    )
    return jsonify(result), 200


@notifications_bp.route("/notifications", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def create_notification():
    """Direct operational In-App notification dispatch endpoint."""
    data = request.get_json(silent=True)
    if not data or "message" not in data:
        raise BadRequestError("'message' is required.")

    notif = NotificationService.create_notification(
        channel=Notification.CHANNEL_IN_APP,
        recipient=data.get("recipient") or g.current_user.email,
        message=data["message"],
        alert_id=data.get("alert_id"),
        user_id=data.get("user_id") or g.current_user.id,
        event_type=data.get("event_type", "MANUAL_DISPATCH"),
    )
    return jsonify({
        "notification": notif.to_dict(),
        "message": f"In-App notification delivered to {notif.recipient}.",
    }), 201
