"""
YANTRAASTRA Telemetry Model
Strict identifier semantics:
- machine_id references the physical machine asset.
- source_record_id stores dataset/source record IDs (e.g. AI4I Product ID 'L47230' or UDI '1').
- source_id_type explicitly designates the record origin ('PRODUCT_ID', 'UDI', 'RECORD_ID').
"""

from datetime import datetime
from backend.extensions import db


class TelemetryRecord(db.Model):
    __tablename__ = "telemetry_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_id = db.Column(db.String(100), db.ForeignKey("machines.machine_id", ondelete="CASCADE"), nullable=False, index=True)
    source_record_id = db.Column(db.String(100), nullable=True, index=True)
    source_id_type = db.Column(db.String(50), nullable=True)
    timestamp = db.Column(db.Float, nullable=False, index=True)
    raw_data = db.Column(db.JSON, nullable=False)
    engineered_features = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    predictions = db.relationship("Prediction", backref="telemetry_record", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "machine_id": self.machine_id,
            "source_record_id": self.source_record_id,
            "source_id_type": self.source_id_type,
            "timestamp": self.timestamp,
            "raw_data": self.raw_data,
            "engineered_features": self.engineered_features,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
