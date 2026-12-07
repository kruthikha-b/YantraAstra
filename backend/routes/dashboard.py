"""
YANTRAASTRA Dashboard Routes Blueprint
Serves aggregated health statistics and paginated machine risk summaries.
"""

from flask import Blueprint, request, jsonify, g
from backend.services.dashboard_service import DashboardService
from backend.services.machine_service import MachineService
from backend.middleware.auth import require_auth
from backend.utils.pagination import paginate_query

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard/summary", methods=["GET"])
@require_auth
def get_dashboard_summary():
    """Returns database-computed plant health metrics and risk counts scoped to tenant."""
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    summary = DashboardService.get_summary_metrics(company_id=company_id)
    return jsonify(summary), 200


@dashboard_bp.route("/dashboard/machines", methods=["GET"])
@require_auth
def get_dashboard_machines():
    """Returns paginated machines with their most recent prediction status scoped to tenant."""
    plant_id = request.args.get("plant_id", type=int)
    risk_state = request.args.get("risk_state")
    status = request.args.get("status")
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None

    query = MachineService.get_machines_query(
        plant_id=plant_id,
        risk_state=risk_state,
        operational_status=status,
        company_id=company_id,
    )

    res = paginate_query(query, serialize_fn=DashboardService.get_machine_risk_summary)
    return jsonify(res), 200
