"""
YANTRAASTRA Model Version Routes Blueprint
Exposes metadata and validation metrics from ml.inference.model_registry.
"""

from flask import Blueprint, jsonify
from backend.middleware.auth import require_auth
from backend.errors.handlers import NotFoundError
from ml.inference.model_registry import default_model_registry

models_bp = Blueprint("models", __name__)


@models_bp.route("/models", methods=["GET"])
@require_auth
def list_models():
    """Returns all registered models with their training metrics."""
    models = default_model_registry.list_models()
    return jsonify({"models": models}), 200


@models_bp.route("/models/<string:model_id>", methods=["GET"])
@require_auth
def get_model(model_id: str):
    """
    Returns detailed metadata for a registered model by model_id, model_name, or name:version.
    """
    # Check by model_id directly
    try:
        meta = default_model_registry.get_model_metadata(model_id)
        return jsonify({"model": meta.to_dict()}), 200
    except KeyError:
        pass

    # Search by model_name or composite name
    for m in default_model_registry.list_models():
        if m["model_id"] == model_id or m["model_name"] == model_id or f"{m['model_name']}:{m['version']}" == model_id:
            return jsonify({"model": m}), 200

    raise NotFoundError(f"Model '{model_id}' not found in registry.")
