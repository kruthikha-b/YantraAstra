"""
YANTRAASTRA Alert Routes Blueprint
"""

from flask import Blueprint, request, jsonify, g
from backend.services.alert_service import AlertService
from backend.services.machine_service import MachineService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.utils.pagination import paginate_query

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/alerts", methods=["GET"])
@require_auth
def list_alerts():
    machine_id = request.args.get("machine_id")
    alert_state = request.args.get("alert_state")
    status = request.args.get("status")
    severity = request.args.get("severity")
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None

    query = AlertService.get_alerts_query(
        machine_id=machine_id,
        alert_state=alert_state,
        status=status,
        severity=severity,
        company_id=company_id,
    )
    res = paginate_query(query)
    return jsonify(res), 200


@alerts_bp.route("/alerts/<int:alert_id>", methods=["GET"])
@require_auth
def get_alert(alert_id: int):
    alert = AlertService.get_alert_by_id(alert_id)
    MachineService.get_machine_by_id(alert.machine_id, company_id=g.current_user.company_id)
    return jsonify({"alert": alert.to_dict()}), 200


@alerts_bp.route("/alerts/<int:alert_id>/acknowledge", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def acknowledge_alert(alert_id: int):
    alert = AlertService.get_alert_by_id(alert_id)
    MachineService.get_machine_by_id(alert.machine_id, company_id=g.current_user.company_id)
    alert = AlertService.acknowledge_alert(alert_id, user_id=g.current_user.id)
    return jsonify({"message": "Alert acknowledged.", "alert": alert.to_dict()}), 200


@alerts_bp.route("/alerts/<int:alert_id>/resolve", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def resolve_alert(alert_id: int):
    alert = AlertService.get_alert_by_id(alert_id)
    MachineService.get_machine_by_id(alert.machine_id, company_id=g.current_user.company_id)
    alert = AlertService.resolve_alert(alert_id, user_id=g.current_user.id)
    return jsonify({"message": "Alert resolved.", "alert": alert.to_dict()}), 200
