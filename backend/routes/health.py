"""
YANTRAASTRA Health Endpoint Blueprint
"""

from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def get_health():
    """
    GET /api/v1/health
    Returns service health status.
    """
    return jsonify({
        "status": "ok",
        "service": "yantraastra",
    }), 200
