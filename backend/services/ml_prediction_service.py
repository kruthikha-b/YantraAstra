"""YANTRAASTRA production ML prediction service.

This service persists the output of UnifiedInferencePipeline without duplicating
ML logic in Flask. Classification probabilities remain null for RUL-only models;
AI4I does not receive fabricated RUL values.
"""

from datetime import datetime
import time
from numbers import Real
from typing import Any, Dict, Optional

from backend.extensions import db
from backend.models.machine import Machine
from backend.models.telemetry import TelemetryRecord
from backend.models.ml import (
    Prediction,
    HorizonPrediction,
    PredictionExplanation,
    ModelVersion,
)
from backend.models.maintenance import Alert, DeadlineRevision
from backend.errors.handlers import NotFoundError
from ml.inference.unified_service import UnifiedInferencePipeline
from ml.inference.model_registry import default_model_registry


class MLPredictionService:
    """Persist unified inference results and synchronize machine alert state."""

    _pipeline: Optional[UnifiedInferencePipeline] = None

    @classmethod
    def get_pipeline(cls) -> UnifiedInferencePipeline:
        """Return the lazily initialized shared inference pipeline."""
        if cls._pipeline is None:
            cls._pipeline = UnifiedInferencePipeline()
        return cls._pipeline

    @staticmethod
    def sync_model_versions() -> None:
        """Register models from the ML registry in the application database."""
        for model in default_model_registry.list_models():
            model_name = model.get("model_name")
            version = model.get("version")
            if not model_name or not version:
                continue

            existing = ModelVersion.query.filter_by(
                model_name=model_name,
                version=version,
            ).first()
            if existing:
                continue

            db.session.add(
                ModelVersion(
                    model_name=model_name,
                    version=version,
                    task_type=str(model.get("target_type", "classification")).lower(),
                    model_type=model.get("notes", "production_model"),
                    is_production=True,
                    metrics=model.get("evaluation_metrics"),
                    feature_names=model.get("feature_names"),
                    hyperparameters={},
                    artifact_path=model.get("model_artifact"),
                )
            )
        db.session.commit()

    @staticmethod
    def _round_if_number(value: Any, digits: int = 4) -> Any:
        """Round numeric values while preserving None and non-numeric values."""
        if isinstance(value, Real) and not isinstance(value, bool):
            return round(float(value), digits)
        return value

    @classmethod
    def predict_for_machine(
        cls,
        machine_id: str,
        telemetry_payload: Dict[str, Any],
        horizon_features: Optional[Any] = None,
        horizon_dataset: Optional[str] = None,
        override_horizon_value: Optional[float] = None,
        override_horizon_unit: Optional[str] = None,
        explain: bool = True,
    ) -> Dict[str, Any]:
        """Run inference, persist results, and update machine risk state."""
        if not isinstance(telemetry_payload, dict):
            raise ValueError("telemetry_payload must be a JSON object.")

        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if machine is None:
            raise NotFoundError(f"Machine '{machine_id}' not found.")

        timestamp_value = telemetry_payload.get("timestamp", time.time())
        try:
            timestamp_value = float(timestamp_value)
        except (TypeError, ValueError):
            timestamp_value = time.time()

        pipeline = cls.get_pipeline()

        # Validate and extract only the telemetry identifiers/sensor data used by
        # the telemetry table. Dataset features are passed separately to inference.
        from backend.services.telemetry_service import TelemetryService

        _, source_record_id, source_id_type, record_timestamp, raw_sensors = (
            TelemetryService.validate_and_extract_identifiers(
                payload=telemetry_payload,
                machine_id=machine.machine_id,
            )
        )

        telemetry_record = TelemetryRecord.query.filter_by(
            machine_id=machine.machine_id,
            timestamp=record_timestamp,
        ).first()

        if telemetry_record is None:
            telemetry_record = TelemetryRecord(
                machine_id=machine.machine_id,
                source_record_id=source_record_id,
                source_id_type=source_id_type,
                timestamp=record_timestamp,
                raw_data=raw_sensors,
            )
            db.session.add(telemetry_record)
            db.session.flush()

        try:
            pipeline_output = pipeline.process_telemetry(
                raw_telemetry=telemetry_payload,
                machine_id=machine.machine_id,
                horizon_features=horizon_features,
                horizon_dataset=horizon_dataset,
                override_horizon_value=override_horizon_value,
                override_horizon_unit=override_horizon_unit,
                machine_type=(
                    machine.machine_type.name if machine.machine_type else None
                ),
                timestamp=timestamp_value,
                explain=explain,
            )

            # Newer pipeline versions return model_version directly. The fallback
            # supports the currently registered classifier/horizon metadata shape.
            model_version = pipeline_output.get("model_version")
            classifier_metadata = pipeline_output.get("classifier_metadata") or {}
            if not model_version and classifier_metadata:
                model_name = classifier_metadata.get("model_name")
                model_ver = classifier_metadata.get("version")
                if model_name and model_ver:
                    model_version = f"{model_name}:{model_ver}"
            if not model_version:
                horizon_model = pipeline_output.get("horizon_model")
                if horizon_model:
                    model_version = str(horizon_model)
            if not model_version:
                raise RuntimeError(
                    "Prediction pipeline did not provide a model version."
                )

            raw_probability = pipeline_output.get("failure_probability_raw")
            calibrated_probability = pipeline_output.get(
                "failure_probability_calibrated"
            )
            failure_predicted = pipeline_output.get("is_failure_predicted")

            # 1. Persist the core prediction. RUL-only model outputs intentionally
            # keep classification fields as None; the DB schema must allow NULL.
            prediction = Prediction(
                machine_id=machine.machine_id,
                telemetry_record_id=telemetry_record.id,
                model_version=model_version,
                source_record_id=pipeline_output.get("source_record_id"),
                source_id_type=pipeline_output.get("source_id_type"),
                failure_probability_raw=raw_probability,
                failure_probability_calibrated=calibrated_probability,
                is_failure_predicted=failure_predicted,
                alert_state=pipeline_output["alert_state"],
                status_summary=pipeline_output["status_summary"],
                timestamp=timestamp_value,
            )
            db.session.add(prediction)
            db.session.flush()

            # 2. Persist the horizon. Unsupported horizons stay null.
            horizon_record = HorizonPrediction(
                prediction_id=prediction.id,
                machine_id=machine.machine_id,
                horizon_value=pipeline_output.get("horizon_value"),
                horizon_unit=pipeline_output.get("horizon_unit"),
                horizon_type=pipeline_output.get("horizon_type", "NOT_SUPPORTED"),
                latest_safe_start=pipeline_output.get("latest_safe_start"),
                latest_safe_start_unit=pipeline_output.get(
                    "latest_safe_start_unit"
                ),
                safe_window_remaining=pipeline_output.get("safe_window_remaining"),
                is_overdue=pipeline_output.get("is_overdue", False),
                is_buffer_compromised=pipeline_output.get(
                    "is_buffer_compromised", False
                ),
            )
            db.session.add(horizon_record)

            # 3. Persist explanation truthfully. RUL-only predictions do not get
            # mislabeled as TreeSHAP explanations.
            shap_data = pipeline_output.get("shap_explanation") or {}
            raw_top_features = (
                shap_data.get("top_contributors")
                or shap_data.get("top_attributions")
                or shap_data.get("top_features")
                or []
            )
            top_features = []
            for feature in raw_top_features:
                if not isinstance(feature, dict):
                    continue
                feature_name = (
                    feature.get("feature_name") or feature.get("feature") or ""
                )
                attribution = (
                    feature.get("shap_contribution")
                    if "shap_contribution" in feature
                    else feature.get("attribution")
                )
                feature_value = (
                    feature.get("feature_value")
                    if "feature_value" in feature
                    else feature.get("value")
                )
                default_direction = (
                    "INCREASES_FAILURE_RISK"
                    if isinstance(attribution, Real) and attribution > 0
                    else "DECREASES_FAILURE_RISK"
                )
                top_features.append(
                    {
                        "feature": feature_name,
                        "feature_name": feature_name,
                        "attribution": cls._round_if_number(attribution),
                        "shap_contribution": cls._round_if_number(attribution),
                        "value": cls._round_if_number(feature_value),
                        "feature_value": cls._round_if_number(feature_value),
                        "direction": feature.get("direction", default_direction),
                    }
                )

            base_value = shap_data.get("base_expected_value")
            if base_value is None:
                base_value = shap_data.get("base_value")
            summary_text = (
                shap_data.get("methodology_disclaimer")
                or shap_data.get("explanation_wording")
            )
            explanation_method = shap_data.get("method")
            if not explanation_method:
                explanation_method = "TreeSHAP" if shap_data else "NOT_APPLICABLE"
            if not summary_text and not shap_data:
                summary_text = (
                    "No classifier SHAP explanation is available for this prediction."
                )

            explanation_record = PredictionExplanation(
                prediction_id=prediction.id,
                method=explanation_method,
                base_value=base_value,
                top_features=top_features,
                raw_attributions=(
                    shap_data.get("all_contributions")
                    or shap_data.get("all_attributions")
                ),
                summary_text=summary_text,
            )
            db.session.add(explanation_record)

            # 4. Record LSS revisions only when a genuine LSS exists. Never compare
            # values in different units (e.g. hours against cycles).
            new_deadline = pipeline_output.get("latest_safe_start")
            deadline_unit = pipeline_output.get("latest_safe_start_unit")
            if new_deadline is not None:
                previous_revision = (
                    DeadlineRevision.query.filter_by(
                        machine_id=machine.machine_id
                    )
                    .order_by(DeadlineRevision.timestamp.desc())
                    .first()
                )
                previous_deadline = None
                if (
                    previous_revision is not None
                    and previous_revision.deadline_unit == deadline_unit
                ):
                    previous_deadline = previous_revision.new_deadline

                delta = (
                    float(new_deadline) - float(previous_deadline)
                    if previous_deadline is not None
                    else 0.0
                )
                if previous_deadline is None:
                    trend = "INITIAL"
                    reason = "Initial Latest Safe Start established for this unit."
                elif delta < -0.5:
                    trend = "ACCELERATING"
                    reason = (
                        f"Latest Safe Start shortened by {abs(delta):.2f} "
                        f"{deadline_unit}."
                    )
                elif delta > 0.5:
                    trend = "DECELERATING"
                    reason = (
                        f"Latest Safe Start extended by {delta:.2f} {deadline_unit}."
                    )
                else:
                    trend = "STABLE"
                    reason = "Latest Safe Start stable within nominal variance."

                db.session.add(
                    DeadlineRevision(
                        machine_id=machine.machine_id,
                        prediction_id=prediction.id,
                        old_deadline=previous_deadline,
                        new_deadline=new_deadline,
                        revision_delta=delta,
                        deadline_unit=deadline_unit,
                        trend=trend,
                        reason=reason,
                        timestamp=timestamp_value,
                    )
                )

            # 5. Synchronize risk state and persist state changes/escalations.
            new_state = pipeline_output["alert_state"]
            previous_state = machine.risk_state
            machine.risk_state = new_state
            machine.updated_at = datetime.utcnow()

            from backend.utils.machine_guidance import format_human_alert
            human_alert = format_human_alert(
                alert_state=new_state,
                machine_id=machine.machine_id,
                machine_name=machine.name,
                machine_type_name=(machine.machine_type.name if machine.machine_type else None),
                calibrated_risk=calibrated_probability,
                safe_window_remaining=pipeline_output.get("safe_window_remaining"),
                unit=pipeline_output.get("horizon_unit"),
                horizon_value=pipeline_output.get("horizon_value"),
                sensor_data=raw_sensors,
            )

            if new_state in ("YELLOW", "ORANGE", "RED", "OVERDUE"):
                severity_by_state = {
                    "YELLOW": "WARNING",
                    "ORANGE": "CRITICAL",
                    "RED": "CRITICAL",
                    "OVERDUE": "EMERGENCY",
                }
                alert = Alert(
                    machine_id=machine.machine_id,
                    prediction_id=prediction.id,
                    alert_state=new_state,
                    previous_state=previous_state,
                    severity=severity_by_state.get(new_state, "WARNING"),
                    safe_window_remaining=pipeline_output.get("safe_window_remaining"),
                    calibrated_risk=calibrated_probability,
                    unit=pipeline_output.get("horizon_unit"),
                    delivery_channels=["IN_APP"],
                    message=f"{human_alert['plain_summary']} Next step: {human_alert['recommended_action']}",
                    status=Alert.STATUS_ACTIVE,
                )
                db.session.add(alert)
                db.session.flush()

                try:
                    from backend.services.notification_service import NotificationService
                    NotificationService.dispatch_alert_notifications(alert, machine)
                except Exception as exc:
                    import sys
                    print(f"[YANTRA ASTRA NOTIFICATION WARNING] {exc}", file=sys.stderr)
            elif previous_state in ("YELLOW", "ORANGE", "RED", "OVERDUE"):
                # Machine recovered to GREEN: auto-resolve open alerts and send an In-App recovery notice
                open_alerts = Alert.query.filter(
                    Alert.machine_id == machine.machine_id,
                    Alert.status.in_([Alert.STATUS_ACTIVE, Alert.STATUS_ACKNOWLEDGED]),
                ).all()
                now_dt = datetime.utcnow()
                for oa in open_alerts:
                    oa.status = Alert.STATUS_RESOLVED
                    oa.resolved_at = now_dt
                    oa.updated_at = now_dt
                try:
                    from backend.services.notification_service import NotificationService
                    NotificationService.dispatch_recovery_notification(machine, human_alert["plain_summary"])
                except Exception:
                    pass

            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        return {
            "prediction_id": prediction.id,
            "machine_id": machine.machine_id,
            "source_record_id": pipeline_output.get("source_record_id"),
            "source_id_type": pipeline_output.get("source_id_type"),
            "failure_probability_raw": cls._round_if_number(raw_probability),
            "failure_probability_calibrated": cls._round_if_number(
                calibrated_probability
            ),
            "is_failure_predicted": failure_predicted,
            "prediction_state": new_state,
            "horizon_value": cls._round_if_number(
                pipeline_output.get("horizon_value")
            ),
            "horizon_unit": pipeline_output.get("horizon_unit"),
            "horizon_type": pipeline_output.get("horizon_type", "NOT_SUPPORTED"),
            "latest_safe_start": cls._round_if_number(
                pipeline_output.get("latest_safe_start")
            ),
            "latest_safe_start_unit": pipeline_output.get("latest_safe_start_unit"),
            "safe_window_remaining": cls._round_if_number(
                pipeline_output.get("safe_window_remaining")
            ),
            "alert_state": new_state,
            "status_summary": pipeline_output["status_summary"],
            "shap_explanation": {
                "method": explanation_method,
                "base_value": cls._round_if_number(base_value),
                "top_features": top_features,
                "summary": summary_text,
            },
            "model_version": model_version,
            "timestamp": timestamp_value,
        }
