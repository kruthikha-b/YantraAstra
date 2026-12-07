"""
YANTRAASTRA Plant Routes Blueprint
"""

from flask import Blueprint, request, jsonify, g
from backend.services.auth_service import AuthService
from backend.services.maintenance_config_service import MaintenanceConfigService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role, Plant
from backend.models.maintenance import MaintenanceConfiguration
from backend.errors.handlers import BadRequestError, ForbiddenError
from backend.utils.pagination import paginate_query

plants_bp = Blueprint("plants", __name__)


@plants_bp.route("/plants", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def create_plant():
    data = request.get_json(silent=True)
    if not data or "name" not in data:
        raise BadRequestError("Plant 'name' is required.")
    company_id = int(data.get("company_id") or g.current_user.company_id)
    if company_id != g.current_user.company_id:
        raise ForbiddenError("Cannot create a plant for another organization.")
    plant = AuthService.create_plant(
        company_id=company_id,
        name=data["name"],
        location=data.get("location"),
    )
    return jsonify({"plant": plant.to_dict()}), 201


@plants_bp.route("/plants", methods=["GET"])
@require_auth
def list_plants():
    query = Plant.query
    if hasattr(g, "current_user") and g.current_user and g.current_user.company_id:
        query = query.filter_by(company_id=g.current_user.company_id)
    res = paginate_query(query.order_by(Plant.name.asc()))
    return jsonify(res), 200


@plants_bp.route("/plants/<int:plant_id>", methods=["GET"])
@require_auth
def get_plant(plant_id: int):
    plant = AuthService.get_plant(plant_id)
    if plant.company_id != g.current_user.company_id:
        raise ForbiddenError("Access denied to external plant facility.")
    return jsonify({"plant": plant.to_dict()}), 200


@plants_bp.route("/plants/<int:plant_id>", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def update_plant(plant_id: int):
    plant = AuthService.get_plant(plant_id)
    if plant.company_id != g.current_user.company_id:
        raise ForbiddenError("Access denied to external plant facility.")
    data = request.get_json(silent=True) or {}
    plant = AuthService.update_plant(
        plant_id=plant_id,
        name=data.get("name"),
        location=data.get("location"),
    )
    return jsonify({"plant": plant.to_dict()}), 200


@plants_bp.route("/plants/<int:plant_id>/maintenance-config", methods=["GET", "PUT"])
@require_auth
def plant_maintenance_config(plant_id: int):
    plant = AuthService.get_plant(plant_id)
    if plant.company_id != g.current_user.company_id:
        raise ForbiddenError("Access denied to external plant facility.")
    if request.method == "GET":
        unit = request.args.get("unit", "hours")
        cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_PLANT,
            entity_id=str(plant_id),
            unit=unit,
        ).first()
        return jsonify({"config": cfg.to_dict() if cfg else None}), 200
    else:
        # PUT requires admin or plant manager
        @require_roles(Role.ADMIN, Role.PLANT_MANAGER)
        def _check():
            pass
        _check()
        data = request.get_json(silent=True) or {}
        cfg = MaintenanceConfigService.get_or_create_config(
            entity_type=MaintenanceConfiguration.ENTITY_PLANT,
            entity_id=str(plant_id),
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
