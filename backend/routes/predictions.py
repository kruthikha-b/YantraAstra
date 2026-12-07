"""
YANTRAASTRA Production ML Prediction and History Routes Blueprint
Integrates ml.inference.unified_service without duplicating algorithms in Flask.
"""

from flask import Blueprint, request, jsonify, g, Response
from backend.services.ml_prediction_service import MLPredictionService
from backend.services.machine_service import MachineService
from backend.services.pdf_report_service import PDFReportService
from backend.middleware.auth import require_auth, require_roles
from backend.models.auth import Role
from backend.models.ml import Prediction
from backend.errors.handlers import BadRequestError, NotFoundError
from backend.utils.pagination import paginate_query
from backend.extensions import db

predictions_bp = Blueprint("predictions", __name__)


@predictions_bp.route("/machines/<string:machine_id>/predict", methods=["POST"])
@require_auth
@require_roles(Role.ADMIN, Role.PLANT_MANAGER, Role.MAINTENANCE_ENGINEER)
def run_prediction(machine_id: str):
    """
    POST /api/v1/machines/<machine_id>/predict
    Executes production inference pipeline:
    Telemetry -> Classifier -> Calibration -> Horizon (if supported) -> TreeSHAP -> LSS -> Alert.
    """
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    MachineService.get_machine_by_id(machine_id, company_id=company_id)

    data = request.get_json(silent=True)
    if not data:
        raise BadRequestError("Request body must be valid JSON telemetry record.")

    override_h_val = data.get("override_horizon_value")
    override_h_unit = data.get("override_horizon_unit")
    horizon_dataset = data.get("horizon_dataset")
    explain = data.get("explain", True)

    try:
        res = MLPredictionService.predict_for_machine(
            machine_id=machine_id,
            telemetry_payload=data,
            override_horizon_value=override_h_val,
            override_horizon_unit=override_h_unit,
            horizon_dataset=horizon_dataset,
            explain=explain,
        )
    except ValueError as ve:
        raise BadRequestError(str(ve))
    except KeyError as ke:
        raise BadRequestError(f"Missing required parameter: {ke}")
    return jsonify(res), 200


@predictions_bp.route("/machines/<string:machine_id>/predictions", methods=["GET"])
@require_auth
def get_machine_predictions(machine_id: str):
    """
    GET /api/v1/machines/<machine_id>/predictions
    Retrieves historical predictions with optional filtering.
    """
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    MachineService.get_machine_by_id(machine_id, company_id=company_id)
    query = Prediction.query.filter_by(machine_id=machine_id)

    # Filters
    alert_state = request.args.get("alert_state")
    if alert_state:
        query = query.filter_by(alert_state=alert_state)

    model_version = request.args.get("model_version")
    if model_version:
        query = query.filter_by(model_version=model_version)

    start_time = request.args.get("start_time", type=float)
    if start_time is not None:
        query = query.filter(Prediction.timestamp >= start_time)

    end_time = request.args.get("end_time", type=float)
    if end_time is not None:
        query = query.filter(Prediction.timestamp <= end_time)

    query = query.order_by(Prediction.timestamp.desc())
    res = paginate_query(query, serialize_fn=lambda p: p.to_dict(include_children=True))
    return jsonify(res), 200


@predictions_bp.route("/predictions/<int:prediction_id>", methods=["GET"])
@require_auth
def get_prediction_detail(prediction_id: int):
    """
    GET /api/v1/predictions/<prediction_id>
    Returns full prediction details including SHAP explanation.
    """
    pred = db.session.get(Prediction, prediction_id)
    if not pred:
        raise NotFoundError(f"Prediction with ID {prediction_id} not found.")
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    MachineService.get_machine_by_id(pred.machine_id, company_id=company_id)
    return jsonify({"prediction": pred.to_dict(include_children=True)}), 200


@predictions_bp.route("/machines/<string:machine_id>/report/pdf", methods=["GET"])
@require_auth
def download_machine_pdf_report(machine_id: str):
    """
    GET /api/v1/machines/<machine_id>/report/pdf
    Downloads a complete PDF diagnostic & prediction report for the machine.
    Optional ?prediction_id=<id> highlights a specific prediction run.
    """
    company_id = g.current_user.company_id if hasattr(g, "current_user") and g.current_user else None
    machine = MachineService.get_machine_by_id(machine_id, company_id=company_id)
    prediction_id = request.args.get("prediction_id", type=int)

    pdf_bytes = PDFReportService.generate_machine_report(machine, prediction_id=prediction_id)
    suffix = f"_pred_{prediction_id}" if prediction_id else ""
    filename = f"YantraAstra_{machine.machine_id}{suffix}_Report.pdf"

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
