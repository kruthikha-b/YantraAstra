"""
YANTRAASTRA Telemetry Routes Blueprint
Handles single telemetry ingestion, bulk CSV parsing, and streaming external ingest.
"""

from flask import Blueprint, request, jsonify
from backend.services.telemetry_service import TelemetryService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.errors.handlers import BadRequestError
from backend.utils.pagination import paginate_query

telemetry_bp = Blueprint("telemetry", __name__)


@telemetry_bp.route("/machines/<string:machine_id>/telemetry", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def ingest_machine_telemetry(machine_id: str):
    """A. Individual machine telemetry ingestion."""
    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON.")
    record = TelemetryService.ingest_single(machine_id=machine_id, telemetry_data=data)
    return jsonify({"message": "Telemetry ingested successfully.", "telemetry": record.to_dict()}), 201


@telemetry_bp.route("/machines/<string:machine_id>/telemetry", methods=["GET"])
@require_auth
def get_machine_telemetry(machine_id: str):
    """Retrieves paginated telemetry history for a machine."""
    query = TelemetryService.get_machine_telemetry_query(machine_id)
    res = paginate_query(query)
    return jsonify(res), 200


@telemetry_bp.route("/telemetry/bulk", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def ingest_bulk_csv():
    """B. Bulk CSV upload."""
    default_machine_id = request.form.get("machine_id") or request.args.get("machine_id")

    if "file" in request.files:
        file = request.files["file"]
        if not file.filename.endswith(".csv"):
            raise BadRequestError("Uploaded file must be a CSV file.")
        content = file.read().decode("utf-8")
    else:
        # Check raw CSV body
        content = request.get_data(as_text=True)
        if not content or not content.strip():
            raise BadRequestError("Missing CSV file or CSV text body.")

    res = TelemetryService.ingest_bulk_csv(csv_content=content, default_machine_id=default_machine_id)
    return jsonify(res), 200


@telemetry_bp.route("/telemetry/ingest", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER)
def ingest_external_stream():
    """C. REST ingestion endpoint for external systems / streams."""
    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON.")

    if isinstance(data, list):
        # Batch of telemetry records
        ingested = []
        for item in data:
            rec = TelemetryService.ingest_single(
                machine_id=item.get("machine_id"),
                telemetry_data=item,
            )
            ingested.append(rec.id)
        return jsonify({"ingested_count": len(ingested), "record_ids": ingested}), 201
    elif isinstance(data, dict):
        rec = TelemetryService.ingest_single(
            machine_id=data.get("machine_id"),
            telemetry_data=data,
        )
        return jsonify({"message": "Telemetry ingested.", "telemetry": rec.to_dict()}), 201
    else:
        raise BadRequestError("Payload must be a JSON object or array of objects.")
