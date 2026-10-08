"""
YANTRAASTRA MachineType Routes Blueprint
"""

from flask import Blueprint, request, jsonify
from backend.services.machine_service import MachineService
from backend.services.maintenance_config_service import MaintenanceConfigService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.models.maintenance import MaintenanceConfiguration
from backend.errors.handlers import BadRequestError

machine_types_bp = Blueprint("machine_types", __name__)


@machine_types_bp.route("/machine-types", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN)
def create_machine_type():
    data = request.get_json(silent=True)
    if not data or "name" not in data:
        raise BadRequestError("Machine type 'name' is required.")
    mtype = MachineService.create_machine_type(
        name=data["name"],
        description=data.get("description"),
        schema_config=data.get("schema_config"),
        default_maintenance_duration=float(data.get("default_maintenance_duration", 6.0)),
        default_safety_buffer=float(data.get("default_safety_buffer", 2.0)),
        default_yellow_threshold=float(data.get("default_yellow_threshold", 24.0)),
        default_orange_threshold=float(data.get("default_orange_threshold", 12.0)),
        default_red_threshold=float(data.get("default_red_threshold", 4.0)),
        default_unit=data.get("default_unit", "hours"),
    )
    return jsonify({"machine_type": mtype.to_dict()}), 201


@machine_types_bp.route("/machine-types", methods=["GET"])
@require_auth
def list_machine_types():
    types = MachineService.get_machine_types()
    return jsonify({"machine_types": [t.to_dict() for t in types]}), 200


@machine_types_bp.route("/machine-types/<int:type_id>", methods=["GET"])
@require_auth
def get_machine_type(type_id: int):
    mtype = MachineService.get_machine_type(type_id)
    return jsonify({"machine_type": mtype.to_dict()}), 200


@machine_types_bp.route("/machine-types/<int:type_id>/maintenance-config", methods=["GET", "PUT"])
@require_auth
def machine_type_maintenance_config(type_id: int):
    MachineService.get_machine_type(type_id)
    if request.method == "GET":
        unit = request.args.get("unit", "hours")
        cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE_TYPE,
            entity_id=str(type_id),
            unit=unit,
        ).first()
        return jsonify({"config": cfg.to_dict() if cfg else None}), 200
    else:
        @require_roles(Role.ADMIN)
        def _check():
            pass
        _check()
        data = request.get_json(silent=True) or {}
        cfg = MaintenanceConfigService.get_or_create_config(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE_TYPE,
            entity_id=str(type_id),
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
