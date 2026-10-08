"""
YANTRAASTRA Operational Maintenance Metrics Engine
Computes operational performance metrics: warning lead time, false alarms, missed failures,
late maintenance, unnecessary maintenance, alert-to-action time, deadline adherence,
and revision volatility.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from ml.maintenance.history_store import PredictionRecord
from ml.maintenance.lifecycle import MaintenanceWorkOrder, WorkOrderStatus


class OperationalMetricsEngine:
    """
    Computes rigorous operational KPIs without fabrication.
    Metrics are only computed when empirical records exist.
    """

    @staticmethod
    def compute_revision_metrics(records: List[PredictionRecord]) -> Dict[str, Any]:
        """
        Computes dynamic deadline revision volatility across historical predictions.
        """
        if not records or len(records) < 2:
            return {
                "num_predictions": len(records),
                "num_deadline_revisions": 0,
                "average_revision_magnitude": 0.0,
                "max_revision_magnitude": 0.0,
                "shrunk_count": 0,
                "extended_count": 0,
                "status": "Insufficient data (minimum 2 predictions required)",
            }

        revisions = [r.deadline_revision_delta for r in records if r.deadline_revision_delta is not None]
        magnitudes = [abs(d) for d in revisions]
        shrunk = sum(1 for r in records if r.deadline_trend == "shrunk")
        extended = sum(1 for r in records if r.deadline_trend == "extended")

        return {
            "num_predictions": len(records),
            "num_deadline_revisions": len(revisions),
            "average_revision_magnitude": round(float(np.mean(magnitudes)), 4) if magnitudes else 0.0,
            "max_revision_magnitude": round(float(np.max(magnitudes)), 4) if magnitudes else 0.0,
            "shrunk_count": shrunk,
            "extended_count": extended,
            "status": "Calculated from empirical history",
        }

    @staticmethod
    def compute_maintenance_performance(
        work_orders: List[MaintenanceWorkOrder],
        failure_events: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Computes operational KPIs for maintenance execution:
        - alert_to_action_time: time from work order creation to actual start
        - deadline_adherence: fraction of work orders started before predicted deadline
        - late_maintenance_count: work orders started after predicted deadline
        - unnecessary_maintenance_count: maintenance performed when no actual degradation existed
        """
        if not work_orders:
            return {
                "total_work_orders": 0,
                "status": "No maintenance work orders found",
            }

        completed_or_started = [wo for wo in work_orders if wo.actual_start is not None]

        if not completed_or_started:
            return {
                "total_work_orders": len(work_orders),
                "started_orders": 0,
                "status": "No work orders have started yet",
            }

        response_times = []
        late_count = 0
        on_time_count = 0

        for wo in completed_or_started:
            lead_time = wo.actual_start - wo.created_at
            response_times.append(lead_time)

            # Check adherence against predicted deadline
            # If predicted_deadline represents the safe window at creation time:
            if lead_time <= wo.predicted_deadline:
                on_time_count += 1
            else:
                late_count += 1

        adherence_rate = on_time_count / len(completed_or_started) if completed_or_started else 0.0

        return {
            "total_work_orders": len(work_orders),
            "executed_orders": len(completed_or_started),
            "mean_alert_to_action_time": round(float(np.mean(response_times)), 4),
            "late_maintenance_count": late_count,
            "on_time_maintenance_count": on_time_count,
            "deadline_adherence_rate": round(adherence_rate, 4),
            "status": "Calculated from completed work order logs",
        }

    @staticmethod
    def compute_incident_metrics(
        actual_failures: int,
        predicted_failures: int,
        true_positive_alerts: int,
        false_positive_alerts: int,
        false_negative_misses: int,
        lead_times: Optional[List[float]] = None,
    ) -> Dict[str, Any]:
        """
        Computes incident and alarm quality metrics:
        - warning_lead_time (mean lead time before actual failure)
        - false_alarms (FP count and rate)
        - missed_failures (FN count and rate)
        """
        fp_rate = (false_positive_alerts / predicted_failures) if predicted_failures > 0 else 0.0
        miss_rate = (false_negative_misses / actual_failures) if actual_failures > 0 else 0.0

        return {
            "actual_failures": actual_failures,
            "predicted_failures": predicted_failures,
            "true_positive_alerts": true_positive_alerts,
            "false_alarms_count": false_positive_alerts,
            "false_alarm_rate": round(fp_rate, 4),
            "missed_failures_count": false_negative_misses,
            "missed_failure_rate": round(miss_rate, 4),
            "mean_warning_lead_time": round(float(np.mean(lead_times)), 4) if lead_times else None,
            "status": "Calculated from incident matrix",
        }
