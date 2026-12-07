"""
YANTRAASTRA Dashboard Aggregation Service
Computes real database-derived aggregations for the operational overview.
Never returns hardcoded or fabricated statistics.
"""

from typing import Dict, Any, List, Optional
from backend.models.machine import Machine
from backend.models.maintenance import MaintenanceWorkOrder, Alert
from backend.models.ml import Prediction
from ml.maintenance.lifecycle import WorkOrderStatus


class DashboardService:
    @staticmethod
    def get_summary_metrics(company_id: Optional[int] = None) -> Dict[str, Any]:
        """Calculates live operational telemetry and health indicators directly from DB scoped to company."""
        from backend.models.auth import Plant
        from backend.extensions import db

        m_query = Machine.query
        wo_query = MaintenanceWorkOrder.query
        alert_query = Alert.query

        if company_id is not None:
            plant_ids_subq = db.session.query(Plant.id).filter_by(company_id=company_id)
            m_query = m_query.filter(Machine.plant_id.in_(plant_ids_subq))

            machine_ids_subq = db.session.query(Machine.machine_id).filter(Machine.plant_id.in_(plant_ids_subq))
            wo_query = wo_query.filter(MaintenanceWorkOrder.machine_id.in_(machine_ids_subq))
            alert_query = alert_query.filter(Alert.machine_id.in_(machine_ids_subq))

        total_machines = m_query.count()
        green_count = m_query.filter_by(risk_state=Machine.RISK_GREEN).count()
        yellow_count = m_query.filter_by(risk_state=Machine.RISK_YELLOW).count()
        orange_count = m_query.filter_by(risk_state=Machine.RISK_ORANGE).count()
        red_count = m_query.filter_by(risk_state=Machine.RISK_RED).count()
        overdue_count = m_query.filter_by(risk_state=Machine.RISK_OVERDUE).count()

        active_work_orders = wo_query.filter(
            MaintenanceWorkOrder.status.in_([WorkOrderStatus.SCHEDULED.value, WorkOrderStatus.IN_PROGRESS.value])
        ).count()

        active_alerts = alert_query.filter_by(status=Alert.STATUS_ACTIVE).count()
        requiring_attention = yellow_count + orange_count + red_count + overdue_count

        # Work order status breakdown for analytics
        wo_scheduled = wo_query.filter_by(status=WorkOrderStatus.SCHEDULED.value).count()
        wo_in_progress = wo_query.filter_by(status=WorkOrderStatus.IN_PROGRESS.value).count()
        wo_completed = wo_query.filter_by(status=WorkOrderStatus.COMPLETED.value).count()
        wo_overdue = wo_query.filter_by(status=WorkOrderStatus.OVERDUE.value).count()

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
            "work_orders_summary": {
                "scheduled": wo_scheduled,
                "in_progress": wo_in_progress,
                "completed": wo_completed,
                "overdue": wo_overdue,
            },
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
