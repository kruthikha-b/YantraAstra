"""
YANTRAASTRA Production ML Prediction Service
Directly integrates UnifiedInferencePipeline from ml.inference.unified_service.
Does NOT duplicate ML logic inside Flask.
Strict scientific integrity:
- AI4I tabular data never receives fabricated RUL hours (horizon_type='NOT_SUPPORTED', LSS=None).
- Preserves genuine continuous RUL units (PRONOSTIA hours, CNC cycles).
- Persists Prediction, HorizonPrediction, PredictionExplanation, Alert, and DeadlineRevision.
- Synchronizes physical Machine.risk_state with derived alert state.
"""

from typing import Dict, Any, Optional
import time
from datetime import datetime
from backend.extensions import db
from backend.models.machine import Machine
from backend.models.telemetry import TelemetryRecord
from backend.models.ml import Prediction, HorizonPrediction, PredictionExplanation, ModelVersion
from backend.models.maintenance import Alert, DeadlineRevision
from backend.errors.handlers import BadRequestError, NotFoundError

# Consume ML layer directly
from ml.inference.unified_service import UnifiedInferencePipeline
from ml.inference.model_registry import default_model_registry


class MLPredictionService:
    _pipeline: Optional[UnifiedInferencePipeline] = None

    @classmethod
    def get_pipeline(cls) -> UnifiedInferencePipeline:
        """Lazy singleton initialization of ML pipeline."""
        if cls._pipeline is None:
            cls._pipeline = UnifiedInferencePipeline()
        return cls._pipeline

    @staticmethod
    def sync_model_versions() -> None:
        """Syncs registered models from ML registry into database if missing."""
        for model in default_model_registry.list_models():
            m_name = model.get("model_name")
            m_ver = model.get("version")
            existing = ModelVersion.query.filter_by(
                model_name=m_name,
                version=m_ver,
            ).first()
            if not existing:
                mv = ModelVersion(
                    model_name=m_name,
                    version=m_ver,
                    task_type=model.get("target_type", "classification").lower(),
                    model_type=model.get("notes", "production_model"),
                    is_production=True,
                    metrics=model.get("evaluation_metrics"),
                    feature_names=model.get("feature_names"),
                    hyperparameters={},
                    artifact_path=model.get("model_artifact"),
                )
                db.session.add(mv)
        db.session.commit()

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
        """
        Executes end-to-end production ML prediction and state synchronization.
        """
        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if not machine:
            raise NotFoundError(f"Machine '{machine_id}' not found.")

        pipeline = cls.get_pipeline()
        ts = telemetry_payload.get("timestamp", time.time())
        try:
            ts = float(ts)
        except (ValueError, TypeError):
            ts = time.time()

        # Ingest telemetry record into database if not already present
        # Clean telemetry payload
        from backend.services.telemetry_service import TelemetryService
        resolved_mid, src_id, src_type, record_ts, raw_sensors = TelemetryService.validate_and_extract_identifiers(
            payload=telemetry_payload,
            machine_id=machine.machine_id,
        )

        telem_rec = TelemetryRecord.query.filter_by(
            machine_id=machine.machine_id,
            timestamp=record_ts,
        ).first()

        if not telem_rec:
            telem_rec = TelemetryRecord(
                machine_id=machine.machine_id,
                source_record_id=src_id,
                source_id_type=src_type,
                timestamp=record_ts,
                raw_data=raw_sensors,
            )
            db.session.add(telem_rec)
            db.session.flush()

        # Execute ML inference pipeline
        pipeline_output = pipeline.process_telemetry(
            raw_telemetry=telemetry_payload,
            machine_id=machine.machine_id,
            horizon_features=horizon_features,
            horizon_dataset=horizon_dataset,
            override_horizon_value=override_horizon_value,
            override_horizon_unit=override_horizon_unit,
            machine_type=machine.machine_type.name if machine.machine_type else None,
            timestamp=ts,
            explain=explain,
        )

        model_version_str = f"{pipeline_output['classifier_metadata']['model_name']}:{pipeline_output['classifier_metadata']['version']}"

        # 1. Create Prediction Record
        prediction = Prediction(
            machine_id=machine.machine_id,
            telemetry_record_id=telem_rec.id,
            model_version=model_version_str,
            source_record_id=pipeline_output.get("source_record_id"),
            source_id_type=pipeline_output.get("source_id_type"),
            failure_probability_raw=pipeline_output["failure_probability_raw"],
            failure_probability_calibrated=pipeline_output["failure_probability_calibrated"],
            is_failure_predicted=pipeline_output["is_failure_predicted"],
            alert_state=pipeline_output["alert_state"],
            status_summary=pipeline_output["status_summary"],
            timestamp=ts,
        )
        db.session.add(prediction)
        db.session.flush()

        # 2. Create HorizonPrediction Record
        horizon_rec = HorizonPrediction(
            prediction_id=prediction.id,
            machine_id=machine.machine_id,
            horizon_value=pipeline_output.get("horizon_value"),
            horizon_unit=pipeline_output.get("horizon_unit"),
            horizon_type=pipeline_output.get("horizon_type", "NOT_SUPPORTED"),
            latest_safe_start=pipeline_output.get("latest_safe_start"),
            latest_safe_start_unit=pipeline_output.get("latest_safe_start_unit"),
            safe_window_remaining=pipeline_output.get("safe_window_remaining"),
            is_overdue=pipeline_output.get("is_overdue", False),
            is_buffer_compromised=pipeline_output.get("is_buffer_compromised", False),
        )
        db.session.add(horizon_rec)

        # 3. Create PredictionExplanation Record
        shap_data = pipeline_output.get("shap_explanation", {})
        raw_top_feats = (
            shap_data.get("top_contributors")
            or shap_data.get("top_attributions")
            or shap_data.get("top_features")
            or []
        )
        top_feats = []
        for feat in raw_top_feats:
            fname = feat.get("feature_name") or feat.get("feature") or ""
            attr = feat.get("shap_contribution") if "shap_contribution" in feat else feat.get("attribution", 0.0)
            val = feat.get("feature_value") if "feature_value" in feat else feat.get("value", 0.0)
            top_feats.append({
                "feature": fname,
                "feature_name": fname,
                "attribution": round(attr, 4) if isinstance(attr, (int, float)) else attr,
                "shap_contribution": round(attr, 4) if isinstance(attr, (int, float)) else attr,
                "value": round(val, 4) if isinstance(val, (int, float)) else val,
                "feature_value": round(val, 4) if isinstance(val, (int, float)) else val,
                "direction": feat.get("direction", "INCREASES_FAILURE_RISK" if (isinstance(attr, (int, float)) and attr > 0) else "DECREASES_FAILURE_RISK"),
            })
        base_val = shap_data.get("base_expected_value") or shap_data.get("base_value")
        summary_text = shap_data.get("methodology_disclaimer") or shap_data.get("explanation_wording")

        explanation_rec = PredictionExplanation(
            prediction_id=prediction.id,
            method="TreeSHAP",
            base_value=base_val,
            top_features=top_feats,
            raw_attributions=shap_data.get("all_contributions") or shap_data.get("all_attributions"),
            summary_text=summary_text,
        )
        db.session.add(explanation_rec)

        # 4. Handle Deadline Revision (if genuine deadline exists)
        new_lss = pipeline_output.get("latest_safe_start")
        if new_lss is not None:
            # Check previous deadline for this machine
            last_rev = DeadlineRevision.query.filter_by(
                machine_id=machine.machine_id
            ).order_by(DeadlineRevision.timestamp.desc()).first()

            old_deadline = last_rev.new_deadline if last_rev else None
            delta = (new_lss - old_deadline) if old_deadline is not None else 0.0

            if old_deadline is None:
                trend = "INITIAL"
                reason = "Initial Latest Safe Start established."
            elif delta < -0.5:
                trend = "ACCELERATING"
                reason = f"Degradation accelerating: LSS shortened by {abs(delta):.2f} {pipeline_output.get('latest_safe_start_unit')}."
            elif delta > 0.5:
                trend = "DECELERATING"
                reason = f"Degradation slowed: LSS extended by {delta:.2f} {pipeline_output.get('latest_safe_start_unit')}."
            else:
                trend = "STABLE"
                reason = "Latest Safe Start stable within nominal variance."

            deadline_rev = DeadlineRevision(
                machine_id=machine.machine_id,
                prediction_id=prediction.id,
                old_deadline=old_deadline,
                new_deadline=new_lss,
                revision_delta=delta,
                deadline_unit=pipeline_output.get("latest_safe_start_unit"),
                trend=trend,
                reason=reason,
                timestamp=ts,
            )
            db.session.add(deadline_rev)

        # 5. Handle Alert State Transition
        new_state = pipeline_output["alert_state"]
        prev_state = machine.risk_state

        # Update machine risk state
        machine.risk_state = new_state
        machine.updated_at = datetime.utcnow()

        # If alert state is not GREEN or escalation occurred, record Alert
        if new_state in ("YELLOW", "ORANGE", "RED", "OVERDUE") or new_state != prev_state:
            severity_map = {
                "GREEN": "INFO",
                "YELLOW": "WARNING",
                "ORANGE": "CRITICAL",
                "RED": "CRITICAL",
                "OVERDUE": "EMERGENCY",
            }
            alert_rec = Alert(
                machine_id=machine.machine_id,
                prediction_id=prediction.id,
                alert_state=new_state,
                previous_state=prev_state,
                severity=severity_map.get(new_state, "INFO"),
                safe_window_remaining=pipeline_output.get("safe_window_remaining"),
                calibrated_risk=pipeline_output["failure_probability_calibrated"],
                unit=pipeline_output.get("horizon_unit"),
                delivery_channels=pipeline_output.get("delivery_channels", ["IN_APP"]),
                message=pipeline_output["status_summary"],
                status=Alert.STATUS_ACTIVE,
            )
            db.session.add(alert_rec)

        db.session.commit()

        # Standard API response matching G8 requirements
        return {
            "prediction_id": prediction.id,
            "machine_id": machine.machine_id,
            "source_record_id": pipeline_output.get("source_record_id"),
            "source_id_type": pipeline_output.get("source_id_type"),
            "failure_probability_raw": round(pipeline_output["failure_probability_raw"], 4),
            "failure_probability_calibrated": round(pipeline_output["failure_probability_calibrated"], 4),
            "is_failure_predicted": pipeline_output["is_failure_predicted"],
            "prediction_state": new_state,
            "horizon_value": round(pipeline_output["horizon_value"], 4) if pipeline_output.get("horizon_value") is not None else None,
            "horizon_unit": pipeline_output.get("horizon_unit"),
            "horizon_type": pipeline_output.get("horizon_type"),
            "latest_safe_start": round(pipeline_output["latest_safe_start"], 4) if pipeline_output.get("latest_safe_start") is not None else None,
            "latest_safe_start_unit": pipeline_output.get("latest_safe_start_unit"),
            "safe_window_remaining": round(pipeline_output["safe_window_remaining"], 4) if pipeline_output.get("safe_window_remaining") is not None else None,
            "alert_state": new_state,
            "status_summary": pipeline_output["status_summary"],
            "shap_explanation": {
                "method": "TreeSHAP",
                "base_value": round(base_val, 4) if base_val is not None else None,
                "top_features": top_feats,
                "summary": summary_text,
            },
            "model_version": model_version_str,
            "timestamp": ts,
        }
