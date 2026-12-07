"""
YANTRAASTRA Company Routes Blueprint
"""

from flask import Blueprint, request, jsonify, g
from backend.services.auth_service import AuthService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role, Company
from backend.errors.handlers import BadRequestError, ForbiddenError
from backend.utils.pagination import paginate_query

companies_bp = Blueprint("companies", __name__)


@companies_bp.route("/companies", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN)
def create_company():
    data = request.get_json(silent=True)
    if not data or "name" not in data:
        raise BadRequestError("Company 'name' is required.")
    company = AuthService.create_company(data["name"])
    return jsonify({"company": company.to_dict()}), 201


@companies_bp.route("/companies", methods=["GET"])
@require_auth
def list_companies():
    query = Company.query
    if hasattr(g, "current_user") and g.current_user and g.current_user.company_id:
        query = query.filter_by(id=g.current_user.company_id)
    res = paginate_query(query.order_by(Company.name.asc()))
    return jsonify(res), 200


@companies_bp.route("/companies/<int:company_id>", methods=["GET"])
@require_auth
def get_company(company_id: int):
    if g.current_user.company_id != company_id:
        raise ForbiddenError("Access denied to external organization.")
    company = AuthService.get_company(company_id)
    return jsonify({"company": company.to_dict()}), 200


@companies_bp.route("/companies/<int:company_id>", methods=["PATCH"])
@require_auth
@require_roles(Role.ADMIN)
def update_company(company_id: int):
    if g.current_user.company_id != company_id:
        raise ForbiddenError("Access denied to external organization.")
    data = request.get_json(silent=True)
    if not data or "name" not in data:
        raise BadRequestError("Company 'name' is required.")
    company = AuthService.update_company(company_id, data["name"])
    return jsonify({"company": company.to_dict()}), 200


@companies_bp.route("/companies/<int:company_id>/plants", methods=["GET"])
@require_auth
def get_company_plants(company_id: int):
    if g.current_user.company_id != company_id:
        raise ForbiddenError("Access denied to external organization.")
    plants = AuthService.get_company_plants(company_id)
    return jsonify({"plants": [p.to_dict() for p in plants]}), 200
