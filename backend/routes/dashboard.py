"""
YANTRAASTRA Dashboard Routes Blueprint
Serves aggregated health statistics and paginated machine risk summaries.
"""

from flask import Blueprint, request, jsonify
from backend.services.dashboard_service import DashboardService
from backend.services.machine_service import MachineService
from backend.middleware.auth import require_auth
from backend.utils.pagination import paginate_query

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard/summary", methods=["GET"])
@require_auth
def get_dashboard_summary():
    """Returns database-computed plant health metrics and risk counts."""
    summary = DashboardService.get_summary_metrics()
    return jsonify(summary), 200


@dashboard_bp.route("/dashboard/machines", methods=["GET"])
@require_auth
def get_dashboard_machines():
    """Returns paginated machines with their most recent prediction status."""
    plant_id = request.args.get("plant_id", type=int)
    risk_state = request.args.get("risk_state")
    status = request.args.get("status")

    query = MachineService.get_machines_query(
        plant_id=plant_id,
        risk_state=risk_state,
        operational_status=status,
    )

    res = paginate_query(query, serialize_fn=DashboardService.get_machine_risk_summary)
    return jsonify(res), 200
