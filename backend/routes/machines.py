"""
YANTRAASTRA Machine Routes Blueprint
Supports machine asset lifecycle, configuration overrides, and deadline revision history.
"""

from flask import Blueprint, request, jsonify, g
from datetime import datetime
from backend.services.machine_service import MachineService
from backend.services.maintenance_config_service import MaintenanceConfigService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role, Plant
from backend.models.maintenance import MaintenanceConfiguration, DeadlineRevision
from backend.errors.handlers import BadRequestError, NotFoundError
from backend.utils.pagination import paginate_query

machines_bp = Blueprint("machines", __name__)


@machines_bp.route("/machines", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def create_machine():
    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON.")
    for req_field in ("machine_id", "name", "machine_type_id", "plant_id"):
        if req_field not in data:
            raise BadRequestError(f"Field '{req_field}' is required.")

    plant_id = int(data["plant_id"])
    if hasattr(g, "current_user") and g.current_user and g.current_user.company_id:
        plant = Plant.query.filter_by(id=plant_id, company_id=g.current_user.company_id).first()
        if not plant:
            raise BadRequestError(f"Plant ID {plant_id} does not belong to your organization.")

    inst_date = None
    if data.get("installation_date"):
        try:
            inst_date = datetime.fromisoformat(data["installation_date"])
        except ValueError:
            pass

    machine = MachineService.create_machine(
        machine_id=data["machine_id"],
        name=data["name"],
        machine_type_id=int(data["machine_type_id"]),
        plant_id=plant_id,
        manufacturer=data.get("manufacturer"),
        model=data.get("model"),
        installation_date=inst_date,
        operational_status=data.get("operational_status", "ACTIVE"),
    )
    return jsonify({"machine": machine.to_dict()}), 201


@machines_bp.route("/machines", methods=["GET"])
@require_auth
def list_machines():
    plant_id = request.args.get("plant_id", type=int)
    machine_type_id = request.args.get("machine_type_id", type=int)
    status = request.args.get("status")
    risk_state = request.args.get("risk_state")
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None

    query = MachineService.get_machines_query(
        plant_id=plant_id,
        machine_type_id=machine_type_id,
        operational_status=status,
        risk_state=risk_state,
        company_id=company_id,
    )
    res = paginate_query(query)
    return jsonify(res), 200


@machines_bp.route("/machines/<string:machine_id>", methods=["GET"])
@require_auth
def get_machine(machine_id: str):
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    machine = MachineService.get_machine_by_id(machine_id, company_id=company_id)
    return jsonify({"machine": machine.to_dict()}), 200


@machines_bp.route("/machines/<string:machine_id>", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def update_machine(machine_id: str):
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    MachineService.get_machine_by_id(machine_id, company_id=company_id)
    data = request.get_json(silent=True) or {}
    machine = MachineService.update_machine(machine_id, data)
    return jsonify({"machine": machine.to_dict()}), 200


@machines_bp.route("/machines/<string:machine_id>", methods=["DELETE"])
@require_auth
@require_roles(Role.ADMIN)
def delete_machine(machine_id: str):
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    MachineService.get_machine_by_id(machine_id, company_id=company_id)
    MachineService.delete_machine(machine_id)
    return jsonify({"message": f"Machine '{machine_id}' deleted successfully."}), 200


@machines_bp.route("/machines/<string:machine_id>/maintenance-config", methods=["GET", "PUT"])
@require_auth
def machine_maintenance_config(machine_id: str):
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    machine = MachineService.get_machine_by_id(machine_id, company_id=company_id)
    if request.method == "GET":
        unit = request.args.get("unit", "hours")
        cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE,
            entity_id=machine.machine_id,
            unit=unit,
        ).first()
        effective_cfg = MaintenanceConfigService.resolve_effective_config(machine.machine_id, unit=unit)
        return jsonify({
            "override_config": cfg.to_dict() if cfg else None,
            "effective_config": {
                "unit": effective_cfg.unit,
                "maintenance_duration": effective_cfg.maintenance_duration,
                "safety_buffer": effective_cfg.safety_buffer,
                "yellow_threshold": effective_cfg.yellow_threshold,
                "orange_threshold": effective_cfg.orange_threshold,
                "red_threshold": effective_cfg.red_threshold,
                "risk_threshold_override": effective_cfg.risk_threshold_override,
            },
        }), 200
    else:
        @require_roles(Role.ADMIN, Role.PLANT_MANAGER)
        def _check():
            pass
        _check()
        data = request.get_json(silent=True) or {}
        cfg = MaintenanceConfigService.get_or_create_config(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE,
            entity_id=machine.machine_id,
            unit=data.get("unit", "hours"),
            maintenance_duration=float(data.get("maintenance_duration", 6.0)),
            safety_buffer=float(data.get("safety_buffer", 2.0)),
            yellow_threshold=float(data.get("yellow_threshold", 24.0)),
            orange_threshold=float(data.get("orange_threshold", 12.0)),
            red_threshold=float(data.get("red_threshold", 4.0)),
            risk_threshold_override=float(data.get("risk_threshold_override", 0.70)),
            cooldown_seconds=float(data.get("cooldown_seconds", 3600.0)),
        )
        return jsonify({"config": cfg.to_dict()}), 200


@machines_bp.route("/machines/<string:machine_id>/deadlines", methods=["GET"])
@require_auth
def get_machine_deadlines(machine_id: str):
    """
    G12: Exposes historical revisions of Latest Safe Start.
    """
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    machine = MachineService.get_machine_by_id(machine_id, company_id=company_id)
    query = DeadlineRevision.query.filter_by(machine_id=machine.machine_id).order_by(DeadlineRevision.timestamp.desc())
    res = paginate_query(query)
    return jsonify(res), 200
