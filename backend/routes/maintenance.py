"""
YANTRAASTRA Maintenance Work Orders Routes Blueprint
"""

from flask import Blueprint, request, jsonify, g
from datetime import datetime
from backend.services.maintenance_work_order_service import MaintenanceWorkOrderService
from backend.services.machine_service import MachineService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.errors.handlers import BadRequestError
from backend.utils.pagination import paginate_query

maintenance_bp = Blueprint("maintenance", __name__)


@maintenance_bp.route("/maintenance", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def create_work_order():
    data = request.get_json(silent=True)
    if not data or "machine_id" not in data or "title" not in data:
        raise BadRequestError("'machine_id' and 'title' are required.")

    MachineService.get_machine_by_id(data["machine_id"], company_id=g.current_user.company_id)

    sched_start = None
    if data.get("scheduled_start"):
        try:
            sched_start = datetime.fromisoformat(data["scheduled_start"])
        except ValueError:
            pass

    wo = MaintenanceWorkOrderService.create_work_order(
        machine_id=data["machine_id"],
        title=data["title"],
        description=data.get("description"),
        predicted_deadline=data.get("predicted_deadline"),
        deadline_unit=data.get("deadline_unit"),
        scheduled_start=sched_start,
        technician=data.get("technician"),
        notes=data.get("notes"),
        created_by_user_id=g.current_user.id if hasattr(g, "current_user") else None,
    )
    return jsonify({"work_order": wo.to_dict()}), 201


@maintenance_bp.route("/maintenance", methods=["GET"])
@require_auth
def list_work_orders():
    machine_id = request.args.get("machine_id")
    status = request.args.get("status")
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    query = MaintenanceWorkOrderService.get_work_orders_query(machine_id=machine_id, status=status, company_id=company_id)
    res = paginate_query(query)
    return jsonify(res), 200


@maintenance_bp.route("/maintenance/<string:work_order_id>", methods=["GET"])
@require_auth
def get_work_order(work_order_id: str):
    wo = MaintenanceWorkOrderService.get_work_order(work_order_id)
    MachineService.get_machine_by_id(wo.machine_id, company_id=g.current_user.company_id)
    return jsonify({"work_order": wo.to_dict()}), 200


@maintenance_bp.route("/maintenance/<string:work_order_id>", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def update_work_order(work_order_id: str):
    wo = MaintenanceWorkOrderService.get_work_order(work_order_id)
    MachineService.get_machine_by_id(wo.machine_id, company_id=g.current_user.company_id)
    data = request.get_json(silent=True) or {}
    wo = MaintenanceWorkOrderService.update_work_order(work_order_id, data)
    return jsonify({"work_order": wo.to_dict()}), 200
