"""
YANTRAASTRA ML Prediction and Explainability Models
Entities:
- ModelVersion: Registered machine learning models and metrics
- Prediction: Primary classification inference record
- HorizonPrediction: Time-aware degradation horizon (strictly null/NOT_SUPPORTED for AI4I)
- PredictionExplanation: Local TreeSHAP attributions and feature contributions
"""

from datetime import datetime
from backend.extensions import db


class ModelVersion(db.Model):
    __tablename__ = "model_versions"
    __table_args__ = (
        db.UniqueConstraint("model_name", "version", name="uq_model_name_version"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    model_name = db.Column(db.String(100), nullable=False, index=True)
    version = db.Column(db.String(50), nullable=False, index=True)
    task_type = db.Column(db.String(50), nullable=False)  # 'classification', 'rul_pronostia', 'rul_cnc'
    model_type = db.Column(db.String(100), nullable=False)
    is_production = db.Column(db.Boolean, default=False, nullable=False, index=True)
    metrics = db.Column(db.JSON, nullable=True)
    feature_names = db.Column(db.JSON, nullable=True)
    hyperparameters = db.Column(db.JSON, nullable=True)
    artifact_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "model_name": self.model_name,
            "version": self.version,
            "task_type": self.task_type,
            "model_type": self.model_type,
            "is_production": self.is_production,
            "metrics": self.metrics,
            "feature_names": self.feature_names,
            "hyperparameters": self.hyperparameters,
            "artifact_path": self.artifact_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    telemetry_record_id = db.Column(db.Integer, db.ForeignKey("telemetry_records.id", ondelete="SET NULL"), nullable=True, index=True)
    model_version = db.Column(db.String(100), nullable=False, index=True)
    source_record_id = db.Column(db.String(100), nullable=True)
    source_id_type = db.Column(db.String(50), nullable=True)
    failure_probability_raw = db.Column(db.Float, nullable=True)
    failure_probability_calibrated = db.Column(db.Float, nullable=True)
    is_failure_predicted = db.Column(db.Boolean, nullable=True)
    alert_state = db.Column(db.String(50), nullable=False, index=True)
    status_summary = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.Float, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # 1-to-1 relationships
    horizon_prediction = db.relationship("HorizonPrediction", backref="prediction", uselist=False, cascade="all, delete-orphan")
    explanation = db.relationship("PredictionExplanation", backref="prediction", uselist=False, cascade="all, delete-orphan")
    alerts = db.relationship("Alert", backref="prediction", lazy="dynamic")
    deadline_revision = db.relationship("DeadlineRevision", backref="prediction", uselist=False)

    def to_dict(self, include_children: bool = True):
        data = {
            "id": self.id,
            "machine_id": self.machine_id,
            "telemetry_record_id": self.telemetry_record_id,
            "model_version": self.model_version,
            "source_record_id": self.source_record_id,
            "source_id_type": self.source_id_type,
            "failure_probability_raw": round(self.failure_probability_raw, 4) if self.failure_probability_raw is not None else None,
            "failure_probability_calibrated": round(self.failure_probability_calibrated, 4) if self.failure_probability_calibrated is not None else None,
            "is_failure_predicted": self.is_failure_predicted,
            "alert_state": self.alert_state,
            "status_summary": self.status_summary,
            "timestamp": self.timestamp,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_children:
            data["horizon"] = self.horizon_prediction.to_dict() if self.horizon_prediction else None
            data["explanation"] = self.explanation.to_dict() if self.explanation else None
        return data


class HorizonPrediction(db.Model):
    __tablename__ = "horizon_predictions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    horizon_value = db.Column(db.Float, nullable=True)
    horizon_unit = db.Column(db.String(20), nullable=True)  # 'hours', 'cycles', or None
    horizon_type = db.Column(db.String(50), nullable=False)  # 'RUL_HOURS', 'RUL_CYCLES', 'NOT_SUPPORTED'
    latest_safe_start = db.Column(db.Float, nullable=True)
    latest_safe_start_unit = db.Column(db.String(20), nullable=True)
    safe_window_remaining = db.Column(db.Float, nullable=True)
    is_overdue = db.Column(db.Boolean, default=False, nullable=False)
    is_buffer_compromised = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "prediction_id": self.prediction_id,
            "machine_id": self.machine_id,
            "horizon_value": round(self.horizon_value, 4) if self.horizon_value is not None else None,
            "horizon_unit": self.horizon_unit,
            "horizon_type": self.horizon_type,
            "latest_safe_start": round(self.latest_safe_start, 4) if self.latest_safe_start is not None else None,
            "latest_safe_start_unit": self.latest_safe_start_unit,
            "safe_window_remaining": round(self.safe_window_remaining, 4) if self.safe_window_remaining is not None else None,
            "is_overdue": self.is_overdue,
            "is_buffer_compromised": self.is_buffer_compromised,
        }


class PredictionExplanation(db.Model):
    __tablename__ = "prediction_explanations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    method = db.Column(db.String(50), default="TreeSHAP", nullable=False)
    base_value = db.Column(db.Float, nullable=True)
    top_features = db.Column(db.JSON, nullable=False)  # List of {feature, attribution, value}
    raw_attributions = db.Column(db.JSON, nullable=True)
    summary_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "prediction_id": self.prediction_id,
            "method": self.method,
            "base_value": self.base_value,
            "top_features": self.top_features,
            "summary_text": self.summary_text,
        }
