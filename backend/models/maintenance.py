"""
YANTRAASTRA Maintenance, Alert, and Deadline Models
Entities:
- MaintenanceConfiguration: Hierarchical operational thresholds (Machine -> Type -> Plant -> Company)
- DeadlineRevision: Immutable audit log of Latest Safe Start changes
- Alert: Machine alerts with lifecycle states (ACTIVE, ACKNOWLEDGED, RESOLVED)
- MaintenanceWorkOrder: Work orders tracking SCHEDULED -> IN_PROGRESS -> COMPLETED lifecycle
"""

from datetime import datetime
from backend.extensions import db


class MaintenanceConfiguration(db.Model):
    __tablename__ = "maintenance_configurations"
    __table_args__ = (
        db.UniqueConstraint("entity_type", "entity_id", "unit", name="uq_maint_config_entity_unit"),
    )

    ENTITY_COMPANY = "COMPANY"
    ENTITY_PLANT = "PLANT"
    ENTITY_MACHINE_TYPE = "MACHINE_TYPE"
    ENTITY_MACHINE = "MACHINE"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    entity_type = db.Column(db.String(50), nullable=False, index=True)
    entity_id = db.Column(db.String(100), nullable=False, index=True)
    unit = db.Column(db.String(20), nullable=False)  # 'hours' or 'cycles'
    maintenance_duration = db.Column(db.Float, nullable=False)
    safety_buffer = db.Column(db.Float, nullable=False)
    yellow_threshold = db.Column(db.Float, nullable=False)
    orange_threshold = db.Column(db.Float, nullable=False)
    red_threshold = db.Column(db.Float, nullable=False)
    risk_threshold_override = db.Column(db.Float, default=0.70, nullable=False)
    cooldown_seconds = db.Column(db.Float, default=3600.0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "unit": self.unit,
            "maintenance_duration": self.maintenance_duration,
            "safety_buffer": self.safety_buffer,
            "yellow_threshold": self.yellow_threshold,
            "orange_threshold": self.orange_threshold,
            "red_threshold": self.red_threshold,
            "risk_threshold_override": self.risk_threshold_override,
            "cooldown_seconds": self.cooldown_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class DeadlineRevision(db.Model):
    __tablename__ = "deadline_revisions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True, index=True)
    old_deadline = db.Column(db.Float, nullable=True)
    new_deadline = db.Column(db.Float, nullable=True)
    revision_delta = db.Column(db.Float, nullable=True)
    deadline_unit = db.Column(db.String(20), nullable=True)
    trend = db.Column(db.String(50), nullable=True)
    reason = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.Float, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "machine_id": self.machine_id,
            "prediction_id": self.prediction_id,
            "old_deadline": round(self.old_deadline, 4) if self.old_deadline is not None else None,
            "new_deadline": round(self.new_deadline, 4) if self.new_deadline is not None else None,
            "revision_delta": round(self.revision_delta, 4) if self.revision_delta is not None else None,
            "deadline_unit": self.deadline_unit,
            "trend": self.trend,
            "reason": self.reason,
            "timestamp": self.timestamp,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Alert(db.Model):
    __tablename__ = "alerts"

    STATUS_ACTIVE = "ACTIVE"
    STATUS_ACKNOWLEDGED = "ACKNOWLEDGED"
    STATUS_RESOLVED = "RESOLVED"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True, index=True)
    alert_state = db.Column(db.String(50), nullable=False, index=True)  # GREEN, YELLOW, ORANGE, RED, OVERDUE
    previous_state = db.Column(db.String(50), nullable=True)
    severity = db.Column(db.String(50), nullable=False, index=True)  # INFO, WARNING, CRITICAL, EMERGENCY
    safe_window_remaining = db.Column(db.Float, nullable=True)
    calibrated_risk = db.Column(db.Float, nullable=True)
    unit = db.Column(db.String(20), nullable=True)
    delivery_channels = db.Column(db.JSON, nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default=STATUS_ACTIVE, nullable=False, index=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    acknowledged_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    resolved_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    notifications = db.relationship("Notification", backref="alert", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        machine_obj = getattr(self, "machine", None)
        machine_name = machine_obj.name if machine_obj else None
        machine_type_name = (
            machine_obj.machine_type.name if machine_obj and machine_obj.machine_type else None
        )
        plant_name = machine_obj.plant.name if machine_obj and machine_obj.plant else None

        horizon_val = None
        sensor_data = None
        try:
            pred_obj = getattr(self, "prediction", None)
            if pred_obj:
                if pred_obj.horizon_prediction:
                    horizon_val = pred_obj.horizon_prediction.horizon_value
                if pred_obj.telemetry_record and isinstance(pred_obj.telemetry_record.raw_data, dict):
                    sensor_data = pred_obj.telemetry_record.raw_data
        except Exception:
            pass

        from backend.utils.machine_guidance import format_human_alert
        human = format_human_alert(
            alert_state=self.alert_state,
            machine_id=self.machine_id,
            machine_name=machine_name,
            machine_type_name=machine_type_name,
            calibrated_risk=self.calibrated_risk,
            safe_window_remaining=self.safe_window_remaining,
            unit=self.unit,
            horizon_value=horizon_val,
            sensor_data=sensor_data,
        )

        return {
            "id": self.id,
            "machine_id": self.machine_id,
            "machine_name": machine_name,
            "machine_type_name": machine_type_name,
            "plant_name": plant_name,
            "machine": {
                "machine_id": self.machine_id,
                "name": machine_name,
                "machine_type_name": machine_type_name,
                "plant_name": plant_name,
            } if machine_obj else None,
            "title": human["title"],
            "plain_summary": human["plain_summary"],
            "recommended_action": human["recommended_action"],
            "prediction_id": self.prediction_id,
            "alert_state": self.alert_state,
            "previous_state": self.previous_state,
            "severity": self.severity,
            "safe_window_remaining": round(self.safe_window_remaining, 4) if self.safe_window_remaining is not None else None,
            "calibrated_risk": round(self.calibrated_risk, 4) if self.calibrated_risk is not None else None,
            "unit": self.unit,
            "delivery_channels": ["IN_APP"],
            "message": self.message,
            "status": self.status,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "acknowledged_by_user_id": self.acknowledged_by_user_id,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolved_by_user_id": self.resolved_by_user_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class MaintenanceWorkOrder(db.Model):
    __tablename__ = "maintenance_work_orders"

    STATUS_SCHEDULED = "SCHEDULED"
    STATUS_IN_PROGRESS = "IN_PROGRESS"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_OVERDUE = "OVERDUE"

    STATUSES = [STATUS_SCHEDULED, STATUS_IN_PROGRESS, STATUS_COMPLETED, STATUS_CANCELLED, STATUS_OVERDUE]

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    work_order_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    predicted_deadline = db.Column(db.Float, nullable=True)
    deadline_unit = db.Column(db.String(20), nullable=True)
    status = db.Column(db.String(50), default=STATUS_SCHEDULED, nullable=False, index=True)
    scheduled_start = db.Column(db.DateTime, nullable=True)
    actual_start = db.Column(db.DateTime, nullable=True)
    actual_completion = db.Column(db.DateTime, nullable=True)
    actual_duration = db.Column(db.Float, nullable=True)
    technician = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    created_by = db.relationship("User", foreign_keys=[created_by_user_id])

    def to_dict(self):
        machine_obj = getattr(self, "machine", None)
        return {
            "id": self.id,
            "work_order_id": self.work_order_id,
            "machine_id": self.machine_id,
            "machine_name": machine_obj.name if machine_obj else None,
            "machine_type_name": (
                machine_obj.machine_type.name if machine_obj and machine_obj.machine_type else None
            ),
            "plant_name": machine_obj.plant.name if machine_obj and machine_obj.plant else None,
            "title": self.title,
            "description": self.description,
            "predicted_deadline": round(self.predicted_deadline, 4) if self.predicted_deadline is not None else None,
            "deadline_unit": self.deadline_unit,
            "status": self.status,
            "scheduled_start": self.scheduled_start.isoformat() if self.scheduled_start else None,
            "actual_start": self.actual_start.isoformat() if self.actual_start else None,
            "actual_completion": self.actual_completion.isoformat() if self.actual_completion else None,
            "actual_duration": self.actual_duration,
            "technician": self.technician,
            "notes": self.notes,
            "created_by_user_id": self.created_by_user_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
