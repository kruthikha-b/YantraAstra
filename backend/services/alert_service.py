"""
YANTRAASTRA Alert Service
Integrates ml.maintenance.state_machine AlertState.
Manages alert lifecycle (ACTIVE -> ACKNOWLEDGED -> RESOLVED) with full auditability.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.maintenance import Alert
from backend.models.machine import Machine
from backend.errors.handlers import BadRequestError, NotFoundError, ConflictError
from ml.maintenance.state_machine import AlertState


class AlertService:
    @staticmethod
    def get_alerts_query(
        machine_id: Optional[str] = None,
        alert_state: Optional[str] = None,
        status: Optional[str] = None,
        severity: Optional[str] = None,
    ):
        """Constructs query for alerts with filtering."""
        query = Alert.query
        if machine_id:
            query = query.filter_by(machine_id=machine_id)
        if alert_state:
            query = query.filter_by(alert_state=alert_state)
        if status:
            query = query.filter_by(status=status)
        if severity:
            query = query.filter_by(severity=severity)
        return query.order_by(Alert.created_at.desc())

    @staticmethod
    def get_alert_by_id(alert_id: int) -> Alert:
        alert = db.session.get(Alert, alert_id)
        if not alert:
            raise NotFoundError(f"Alert with ID {alert_id} not found.")
        return alert

    @staticmethod
    def acknowledge_alert(alert_id: int, user_id: int) -> Alert:
        alert = AlertService.get_alert_by_id(alert_id)
        if alert.status == Alert.STATUS_RESOLVED:
            raise BadRequestError("Cannot acknowledge an already resolved alert.")
        
        alert.status = Alert.STATUS_ACKNOWLEDGED
        alert.acknowledged_at = datetime.utcnow()
        alert.acknowledged_by_user_id = user_id
        alert.updated_at = datetime.utcnow()
        db.session.commit()
        return alert

    @staticmethod
    def resolve_alert(alert_id: int, user_id: int) -> Alert:
        alert = AlertService.get_alert_by_id(alert_id)
        if alert.status == Alert.STATUS_RESOLVED:
            raise BadRequestError("Alert is already resolved.")

        alert.status = Alert.STATUS_RESOLVED
        alert.resolved_at = datetime.utcnow()
        alert.resolved_by_user_id = user_id
        alert.updated_at = datetime.utcnow()

        # If this was the most active high-severity alert on the machine, we preserve the machine's risk state
        # (do not artificially reset machine risk to GREEN; that requires new telemetry).
        db.session.commit()
        return alert
