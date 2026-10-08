"""
YANTRAASTRA Dashboard Aggregation Service
Computes real database-derived aggregations for the operational overview.
Never returns hardcoded or fabricated statistics.
"""

from typing import Dict, Any, List
from backend.models.machine import Machine
from backend.models.maintenance import MaintenanceWorkOrder, Alert
from backend.models.ml import Prediction
from ml.maintenance.lifecycle import WorkOrderStatus


class DashboardService:
    @staticmethod
    def get_summary_metrics() -> Dict[str, Any]:
        """Calculates live operational telemetry and health indicators directly from DB."""
        total_machines = Machine.query.count()
        green_count = Machine.query.filter_by(risk_state=Machine.RISK_GREEN).count()
        yellow_count = Machine.query.filter_by(risk_state=Machine.RISK_YELLOW).count()
        orange_count = Machine.query.filter_by(risk_state=Machine.RISK_ORANGE).count()
        red_count = Machine.query.filter_by(risk_state=Machine.RISK_RED).count()
        overdue_count = Machine.query.filter_by(risk_state=Machine.RISK_OVERDUE).count()

        active_work_orders = MaintenanceWorkOrder.query.filter(
            MaintenanceWorkOrder.status.in_([WorkOrderStatus.SCHEDULED.value, WorkOrderStatus.IN_PROGRESS.value])
        ).count()

        active_alerts = Alert.query.filter_by(status=Alert.STATUS_ACTIVE).count()
        requiring_attention = yellow_count + orange_count + red_count + overdue_count

        return {
            "total_machines": total_machines,
            "risk_distribution": {
                "green": green_count,
                "yellow": yellow_count,
                "orange": orange_count,
                "red": red_count,
                "overdue": overdue_count,
            },
            "machines_requiring_attention": requiring_attention,
            "active_maintenance_work_orders": active_work_orders,
            "active_alerts_count": active_alerts,
        }

    @staticmethod
    def get_machine_risk_summary(machine: Machine) -> Dict[str, Any]:
        """Enriches machine metadata with its most recent prediction and alert state."""
        latest_pred = Prediction.query.filter_by(
            machine_id=machine.machine_id
        ).order_by(Prediction.timestamp.desc()).first()

        horizon_info = None
        if latest_pred and latest_pred.horizon_prediction:
            horizon_info = latest_pred.horizon_prediction.to_dict()

        return {
            "id": machine.id,
            "machine_id": machine.machine_id,
            "name": machine.name,
            "machine_type": machine.machine_type.name if machine.machine_type else None,
            "plant": machine.plant.name if machine.plant else None,
            "operational_status": machine.operational_status,
            "risk_state": machine.risk_state,
            "latest_prediction": {
                "failure_probability_calibrated": latest_pred.failure_probability_calibrated if latest_pred else None,
                "status_summary": latest_pred.status_summary if latest_pred else "No telemetry recorded yet.",
                "horizon": horizon_info,
                "timestamp": latest_pred.timestamp if latest_pred else None,
            } if latest_pred else None,
        }
