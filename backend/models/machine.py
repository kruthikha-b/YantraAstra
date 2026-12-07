"""
YANTRAASTRA Machine and MachineType Models
Strict semantic adherence:
- machine_id is the persistent physical asset identifier.
- Never conflated with source record identifiers (e.g. AI4I Product ID or UDI).
"""

from datetime import datetime
from backend.extensions import db


class MachineType(db.Model):
    __tablename__ = "machine_types"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    schema_config = db.Column(db.JSON, nullable=True)  # Expected telemetry schema, features, units
    default_maintenance_duration = db.Column(db.Float, default=6.0, nullable=False)
    default_safety_buffer = db.Column(db.Float, default=2.0, nullable=False)
    default_yellow_threshold = db.Column(db.Float, default=24.0, nullable=False)
    default_orange_threshold = db.Column(db.Float, default=12.0, nullable=False)
    default_red_threshold = db.Column(db.Float, default=4.0, nullable=False)
    default_unit = db.Column(db.String(20), default="hours", nullable=False)  # 'hours' or 'cycles'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    machines = db.relationship("Machine", backref="machine_type", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        from backend.utils.machine_guidance import get_machine_guidance
        guidance = get_machine_guidance(machine_type_name=self.name)
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description or guidance.get("description"),
            "schema_config": self.schema_config,
            "default_maintenance_duration": self.default_maintenance_duration,
            "default_safety_buffer": self.default_safety_buffer,
            "default_yellow_threshold": self.default_yellow_threshold,
            "default_orange_threshold": self.default_orange_threshold,
            "default_red_threshold": self.default_red_threshold,
            "default_unit": self.default_unit,
            "machines_count": self.machines.count(),
            "guidance": guidance,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Machine(db.Model):
    __tablename__ = "machines"

    STATUS_ACTIVE = "ACTIVE"
    STATUS_MAINTENANCE = "MAINTENANCE"
    STATUS_OFFLINE = "OFFLINE"
    STATUS_DECOMMISSIONED = "DECOMMISSIONED"

    RISK_GREEN = "GREEN"
    RISK_YELLOW = "YELLOW"
    RISK_ORANGE = "ORANGE"
    RISK_RED = "RED"
    RISK_OVERDUE = "OVERDUE"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    # machine_id: Persistent physical asset identifier (e.g. MILL-001, CNC-A1)
    machine_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    machine_type_id = db.Column(db.Integer, db.ForeignKey("machine_types.id"), nullable=False, index=True)
    plant_id = db.Column(db.Integer, db.ForeignKey("plants.id", ondelete="CASCADE"), nullable=False, index=True)
    manufacturer = db.Column(db.String(255), nullable=True)
    model = db.Column(db.String(255), nullable=True)
    installation_date = db.Column(db.DateTime, nullable=True)
    operational_status = db.Column(db.String(50), default=STATUS_ACTIVE, nullable=False, index=True)
    risk_state = db.Column(db.String(50), default=RISK_GREEN, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    telemetry_records = db.relationship("TelemetryRecord", backref="machine", cascade="all, delete-orphan", lazy="dynamic")
    predictions = db.relationship("Prediction", backref="machine", cascade="all, delete-orphan", lazy="dynamic")
    alerts = db.relationship("Alert", backref="machine", cascade="all, delete-orphan", lazy="dynamic")
    work_orders = db.relationship("MaintenanceWorkOrder", backref="machine", cascade="all, delete-orphan", lazy="dynamic")
    deadline_revisions = db.relationship("DeadlineRevision", backref="machine", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        latest_pred = None
        latest_sensors = None
        rul_val = None
        rul_unit = None
        lss_val = None
        lss_unit = None
        fail_prob = None

        try:
            from backend.models.ml import Prediction
            from backend.models.telemetry import TelemetryRecord
            latest_pred = self.predictions.order_by(Prediction.timestamp.desc()).first()
            latest_telem = self.telemetry_records.order_by(TelemetryRecord.timestamp.desc()).first()
            if latest_telem and isinstance(latest_telem.raw_data, dict):
                latest_sensors = latest_telem.raw_data
            if latest_pred:
                fail_prob = latest_pred.failure_probability_calibrated
                if latest_pred.horizon_prediction:
                    rul_val = latest_pred.horizon_prediction.horizon_value
                    rul_unit = latest_pred.horizon_prediction.horizon_unit
                    lss_val = latest_pred.horizon_prediction.latest_safe_start
                    lss_unit = latest_pred.horizon_prediction.latest_safe_start_unit
        except Exception:
            pass

        from backend.utils.machine_guidance import get_machine_guidance
        mtype_name = self.machine_type.name if self.machine_type else None
        guidance = get_machine_guidance(
            machine_type_name=mtype_name,
            machine_id=self.machine_id,
            risk_state=self.risk_state,
            sensor_data=latest_sensors,
            horizon_value=rul_val,
            horizon_unit=rul_unit,
            latest_safe_start=lss_val,
        )

        return {
            "id": self.id,
            "machine_id": self.machine_id,
            "name": self.name,
            "machine_type_id": self.machine_type_id,
            "machine_type_name": mtype_name,
            "machine_type": self.machine_type.to_dict() if self.machine_type else None,
            "plant_id": self.plant_id,
            "plant_name": self.plant.name if self.plant else None,
            "manufacturer": self.manufacturer,
            "model": self.model,
            "installation_date": self.installation_date.isoformat() if self.installation_date else None,
            "operational_status": self.operational_status,
            "risk_state": self.risk_state,
            "current_risk_state": self.risk_state,
            "latest_prediction": latest_pred.to_dict(include_children=True) if latest_pred else None,
            "failure_probability": fail_prob,
            "rul_value": rul_val,
            "rul_unit": rul_unit,
            "latest_safe_start": lss_val,
            "latest_safe_start_unit": lss_unit,
            "guidance": guidance,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
