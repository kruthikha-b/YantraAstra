"""
YANTRAASTRA Phase D/E Comprehensive Test Suite
Tests RUL model prediction, unit safety, Latest Safe Start formulation,
dynamic recalculation, alert transitions, maintenance lifecycle, and operational metrics.
"""

import pytest
import numpy as np
import pandas as pd
import time

from ml.rul.rul_regressors import RULPredictor, get_rul_regressors
from ml.maintenance.config import ConfigManager, AssetMaintenanceConfig
from ml.maintenance.deadline_engine import DeadlineEngine, DeadlineResult
from ml.maintenance.state_machine import AlertStateMachine, AlertState
from ml.maintenance.history_store import PredictionHistoryStore
from ml.maintenance.lifecycle import MaintenanceLifecycleManager, WorkOrderStatus
from ml.maintenance.operational_metrics import OperationalMetricsEngine
from ml.maintenance.service import YantraAstraService


class TestRULModels:
    def test_rul_predictor_clipping_and_units(self):
        class DummyModel:
            def predict(self, X):
                return np.array([-5.0, 10.5, 0.0])

        predictor = RULPredictor(
            model=DummyModel(),
            horizon_type="RUL_HOURS",
            horizon_unit="hours",
            model_name="DummyTest",
            version="1.0",
        )
        preds = predictor.predict([[1, 2], [3, 4], [5, 6]])
        assert preds[0] == 0.0  # Clipped from -5.0 to 0.0
        assert preds[1] == 10.5
        assert preds[2] == 0.0

    def test_rul_predictor_invalid_unit_raises(self):
        class DummyModel:
            def predict(self, X):
                return np.array([1.0])

        with pytest.raises(ValueError, match="Invalid horizon_unit"):
            RULPredictor(
                model=DummyModel(),
                horizon_type="RUL_HOURS",
                horizon_unit="lightyears",
            )


class TestDeadlineEngine:
    def test_required_mathematical_formula(self):
        """
        Required mathematical test:
        Horizon = 24 hours, Maintenance = 6 hours, Buffer = 2 hours -> LSS = 16 hours
        """
        config = AssetMaintenanceConfig(
            unit="hours",
            maintenance_duration=6.0,
            safety_buffer=2.0,
        )
        res = DeadlineEngine.calculate_latest_safe_start(
            failure_horizon=24.0,
            horizon_unit="hours",
            config=config,
        )
        assert res.latest_safe_start == 16.0
        assert res.unit == "hours"
        assert res.is_overdue is False
        assert res.is_buffer_compromised is False
        assert res.safe_window_remaining == 16.0

    def test_unit_mismatch_raises_error(self):
        """
        Engine must forbid mixing hours and cycles.
        """
        config = AssetMaintenanceConfig(
            unit="hours",
            maintenance_duration=6.0,
            safety_buffer=2.0,
        )
        with pytest.raises(ValueError, match="Incompatible units"):
            DeadlineEngine.calculate_latest_safe_start(
                failure_horizon=100.0,
                horizon_unit="cycles",
                config=config,
            )

    def test_cycle_based_horizon(self):
        """
        Validates cycle-based deadline calculation.
        """
        config = AssetMaintenanceConfig(
            unit="cycles",
            maintenance_duration=15.0,
            safety_buffer=5.0,
        )
        res = DeadlineEngine.calculate_latest_safe_start(
            failure_horizon=50.0,
            horizon_unit="cycles",
            config=config,
        )
        assert res.latest_safe_start == 30.0
        assert res.unit == "cycles"
        assert res.is_overdue is False
        assert res.safe_window_remaining == 30.0

    def test_critical_edge_case_no_misleading_deadline(self):
        """
        Critical test:
        Horizon = 5h, Maintenance = 6h, Buffer = 2h
        Engine must NOT produce a misleading positive deadline.
        """
        config = AssetMaintenanceConfig(
            unit="hours",
            maintenance_duration=6.0,
            safety_buffer=2.0,
        )
        res = DeadlineEngine.calculate_latest_safe_start(
            failure_horizon=5.0,
            horizon_unit="hours",
            config=config,
        )
        # 5 - 6 - 2 = -3
        assert res.latest_safe_start == -3.0
        assert res.is_overdue is True
        assert res.is_buffer_compromised is True
        assert res.safe_window_remaining == 0.0
        assert "CRITICAL OVERDUE" in res.status_summary

    def test_buffer_compromised_edge_case(self):
        """
        Horizon = 7h, Maintenance = 6h, Buffer = 2h
        Can complete maintenance before raw failure (7 > 6), but safety buffer is eroded (7 < 8).
        """
        config = AssetMaintenanceConfig(
            unit="hours",
            maintenance_duration=6.0,
            safety_buffer=2.0,
        )
        res = DeadlineEngine.calculate_latest_safe_start(
            failure_horizon=7.0,
            horizon_unit="hours",
            config=config,
        )
        assert res.latest_safe_start == -1.0
        assert res.is_overdue is True
        assert res.is_buffer_compromised is True
        assert res.safe_window_remaining == 0.0


class TestDynamicRecalculationAndHistory:
    def test_dynamic_recalculation_and_persistence(self):
        """
        Dynamic test:
        Initial: Horizon = 30h, Maint = 6h, Buffer = 2h -> LSS = 22h
        Updated: Horizon = 18h, Maint = 6h, Buffer = 2h -> LSS = 10h
        Verify both historical predictions remain stored.
        """
        service = YantraAstraService()
        machine_id = "CNC_SPINDLE_01"

        # Prediction 1
        res1 = service.process_telemetry(
            machine_id=machine_id,
            horizon_value=30.0,
            horizon_unit="hours",
            horizon_type="RUL_HOURS",
            failure_probability=0.15,
            calibrated_probability=0.15,
            timestamp=1000.0,
        )
        assert res1["latest_safe_start"] == 22.0
        assert res1["deadline_trend"] == "initial"

        # Prediction 2
        res2 = service.process_telemetry(
            machine_id=machine_id,
            horizon_value=18.0,
            horizon_unit="hours",
            horizon_type="RUL_HOURS",
            failure_probability=0.45,
            calibrated_probability=0.45,
            timestamp=2000.0,
        )
        assert res2["latest_safe_start"] == 10.0
        assert res2["deadline_trend"] == "shrunk"
        assert res2["deadline_revision_delta"] == -12.0

        # Verify history preservation
        history = service.history_store.get_history(machine_id)
        assert len(history) == 2
        assert history[0].latest_safe_start == 22.0
        assert history[1].latest_safe_start == 10.0
        assert history[0].prediction_timestamp == 1000.0
        assert history[1].prediction_timestamp == 2000.0


class TestAlertStateMachine:
    def test_alert_escalation_and_channels(self):
        state_machine = AlertStateMachine(cooldown_seconds=60.0)
        config = AssetMaintenanceConfig(
            unit="hours",
            maintenance_duration=6.0,
            safety_buffer=2.0,
            yellow_threshold=24.0,
            orange_threshold=12.0,
            red_threshold=4.0,
        )

        # 1. Nominal
        d_res1 = DeadlineEngine.calculate_latest_safe_start(40.0, "hours", config)
        notif1 = state_machine.process_telemetry_event("M1", d_res1, 0.10, config, current_timestamp=100.0)
        assert notif1.current_state == AlertState.GREEN
        assert notif1.delivery_channels == ["IN_APP"]

        # 2. Escalate to YELLOW
        d_res2 = DeadlineEngine.calculate_latest_safe_start(30.0, "hours", config)  # safe window 22h <= 24h
        notif2 = state_machine.process_telemetry_event("M1", d_res2, 0.30, config, current_timestamp=200.0)
        assert notif2.current_state == AlertState.YELLOW
        assert notif2.is_escalation is True
        assert "EMAIL" in notif2.delivery_channels

        # 3. Escalate to RED
        d_res3 = DeadlineEngine.calculate_latest_safe_start(11.0, "hours", config)  # safe window 3h <= 4h
        notif3 = state_machine.process_telemetry_event("M1", d_res3, 0.88, config, current_timestamp=300.0)
        assert notif3.current_state == AlertState.RED
        assert notif3.is_escalation is True
        assert "SMS" in notif3.delivery_channels

        # 4. Overdue
        d_res4 = DeadlineEngine.calculate_latest_safe_start(5.0, "hours", config)  # overdue
        notif4 = state_machine.process_telemetry_event("M1", d_res4, 0.95, config, current_timestamp=400.0)
        assert notif4.current_state == AlertState.OVERDUE
        assert "HIGH_PRIORITY_PAGER" in notif4.delivery_channels

    def test_cooldown_and_deduplication(self):
        state_machine = AlertStateMachine(cooldown_seconds=300.0)
        config = AssetMaintenanceConfig(unit="hours", maintenance_duration=6.0, safety_buffer=2.0)

        d_res = DeadlineEngine.calculate_latest_safe_start(40.0, "hours", config)
        notif1 = state_machine.process_telemetry_event("M2", d_res, 0.10, config, current_timestamp=100.0)
        assert notif1.is_suppressed is False

        # Telemetry event 30 seconds later with same state (GREEN)
        notif2 = state_machine.process_telemetry_event("M2", d_res, 0.10, config, current_timestamp=130.0)
        assert notif2.is_suppressed is True
        assert notif2.delivery_channels == []

        # After cooldown expired (350 seconds later)
        notif3 = state_machine.process_telemetry_event("M2", d_res, 0.10, config, current_timestamp=450.0)
        assert notif3.is_suppressed is False
        assert notif3.delivery_channels == ["IN_APP"]


class TestMaintenanceLifecycleAndPostMaintenance:
    def test_work_order_lifecycle(self):
        mgr = MaintenanceLifecycleManager()
        wo = mgr.create_work_order(
            machine_id="M_LATHE_05",
            predicted_deadline=16.0,
            deadline_unit="hours",
            technician="Alice",
            notes="Vibration degradation detected",
            timestamp=1000.0,
        )
        assert wo.status == WorkOrderStatus.SCHEDULED

        # Start maintenance
        wo_started = mgr.start_work_order(wo.work_order_id, actual_start=1050.0)
        assert wo_started.status == WorkOrderStatus.IN_PROGRESS
        assert wo_started.actual_start == 1050.0

        # Complete maintenance
        wo_completed = mgr.complete_work_order(
            wo.work_order_id,
            actual_completion=1110.0,
            notes="Bearing swapped and re-greased",
        )
        assert wo_completed.status == WorkOrderStatus.COMPLETED
        assert wo_completed.actual_duration == 60.0
        assert "Bearing swapped" in wo_completed.notes

    def test_post_maintenance_recalculation(self):
        """
        Verify post-maintenance monitoring:
        Does NOT automatically set risk to zero.
        Calculates new risk and safe start from incoming telemetry.
        """
        service = YantraAstraService()
        machine_id = "M_PUMP_01"

        # Pre-maintenance critical state
        res_pre = service.process_telemetry(
            machine_id=machine_id,
            horizon_value=8.0,
            horizon_unit="hours",
            horizon_type="RUL_HOURS",
            failure_probability=0.92,
            timestamp=100.0,
        )
        assert res_pre["alert_state"] in {"RED", "OVERDUE"}

        # Work order lifecycle
        wo = service.lifecycle_manager.create_work_order(
            machine_id=machine_id,
            predicted_deadline=res_pre["latest_safe_start"],
            deadline_unit="hours",
            timestamp=110.0,
        )
        service.lifecycle_manager.start_work_order(wo.work_order_id, actual_start=120.0)
        service.lifecycle_manager.complete_work_order(wo.work_order_id, actual_completion=180.0)

        # Fresh post-maintenance telemetry arrives showing healthy vibration
        res_post = service.process_telemetry(
            machine_id=machine_id,
            horizon_value=48.0,  # Renewed health
            horizon_unit="hours",
            horizon_type="RUL_HOURS",
            failure_probability=0.03,  # Fresh sensor reading
            timestamp=200.0,
        )
        assert res_post["alert_state"] == "GREEN"
        assert res_post["latest_safe_start"] == 40.0
        assert res_post["deadline_trend"] == "extended"


class TestOperationalMetrics:
    def test_operational_metrics_computation(self):
        service = YantraAstraService()
        m_id = "M_TEST_METRICS"

        # 3 predictions with dynamic shifts
        service.process_telemetry(m_id, 30.0, "hours", "RUL_HOURS", 0.1, timestamp=10.0)
        service.process_telemetry(m_id, 20.0, "hours", "RUL_HOURS", 0.4, timestamp=20.0)
        service.process_telemetry(m_id, 10.0, "hours", "RUL_HOURS", 0.8, timestamp=30.0)

        history = service.history_store.get_history(m_id)
        rev_metrics = OperationalMetricsEngine.compute_revision_metrics(history)

        assert rev_metrics["num_predictions"] == 3
        assert rev_metrics["num_deadline_revisions"] == 2
        assert rev_metrics["shrunk_count"] == 2
        assert rev_metrics["average_revision_magnitude"] == 10.0

        # Create and complete work order
        mgr = MaintenanceLifecycleManager()
        wo = mgr.create_work_order(m_id, predicted_deadline=15.0, deadline_unit="hours", timestamp=10.0)
        mgr.start_work_order(wo.work_order_id, actual_start=20.0)  # lead time = 10 <= 15 (adherent)
        mgr.complete_work_order(wo.work_order_id, actual_completion=30.0)

        perf = OperationalMetricsEngine.compute_maintenance_performance([wo])
        assert perf["total_work_orders"] == 1
        assert perf["deadline_adherence_rate"] == 1.0
        assert perf["on_time_maintenance_count"] == 1
        assert perf["late_maintenance_count"] == 0
