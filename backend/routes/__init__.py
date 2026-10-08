"""
YANTRAASTRA REST API Route Blueprints
Registers all API endpoints under /api/v1/ prefix.
"""

from flask import Blueprint
from backend.routes.health import health_bp
from backend.routes.auth import auth_bp
from backend.routes.companies import companies_bp
from backend.routes.plants import plants_bp
from backend.routes.machine_types import machine_types_bp
from backend.routes.machines import machines_bp
from backend.routes.telemetry import telemetry_bp
from backend.routes.predictions import predictions_bp
from backend.routes.alerts import alerts_bp
from backend.routes.maintenance import maintenance_bp
from backend.routes.models import models_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.notifications import notifications_bp


def register_blueprints(app, url_prefix: str = "/api/v1"):
    api_bp = Blueprint("api_v1", __name__, url_prefix=url_prefix)

    api_bp.register_blueprint(health_bp)
    api_bp.register_blueprint(auth_bp)
    api_bp.register_blueprint(companies_bp)
    api_bp.register_blueprint(plants_bp)
    api_bp.register_blueprint(machine_types_bp)
    api_bp.register_blueprint(machines_bp)
    api_bp.register_blueprint(telemetry_bp)
    api_bp.register_blueprint(predictions_bp)
    api_bp.register_blueprint(alerts_bp)
    api_bp.register_blueprint(maintenance_bp)
    api_bp.register_blueprint(models_bp)
    api_bp.register_blueprint(dashboard_bp)
    api_bp.register_blueprint(notifications_bp)

    app.register_blueprint(api_bp)
