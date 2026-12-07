"""
YANTRAASTRA Adaptive Maintenance Service
Unified end-to-end service coordinating failure risk, horizon estimation,
unit-safe deadline calculation, alert escalation, and history persistence.
Strictly handles absence of continuous horizon without inventing deadlines.
"""

from typing import Dict, Any, Optional, Union
import time
import numpy as np
import pandas as pd

from ml.maintenance.config import ConfigManager, AssetMaintenanceConfig
from ml.maintenance.deadline_engine import DeadlineEngine, DeadlineResult
from ml.maintenance.state_machine import AlertStateMachine, AlertNotification, AlertState
from ml.maintenance.history_store import PredictionHistoryStore, PredictionRecord
from ml.maintenance.lifecycle import MaintenanceLifecycleManager
from ml.rul.rul_regressors import RULPredictor


class YantraAstraService:
    """
    Core service coordinating the YANTRAASTRA time-aware adaptive maintenance workflow.
    Provides backend-independent operational decision outputs.
    """

    def __init__(
        self,
        config_manager: Optional[ConfigManager] = None,
        state_machine: Optional[AlertStateMachine] = None,
        history_store: Optional[PredictionHistoryStore] = None,
        lifecycle_manager: Optional[MaintenanceLifecycleManager] = None,
    ):
        self.config_manager = config_manager or ConfigManager()
        self.state_machine = state_machine or AlertStateMachine(cooldown_seconds=3600.0)
        self.history_store = history_store or PredictionHistoryStore()
        self.lifecycle_manager = lifecycle_manager or MaintenanceLifecycleManager()

    def process_telemetry(
        self,
        machine_id: Optional[str] = None,
        horizon_value: Optional[float] = None,
        horizon_unit: Optional[str] = None,
        horizon_type: str = "NOT_SUPPORTED",
        failure_probability: Optional[float] = None,
        calibrated_probability: Optional[float] = None,
        model_version: str = "v1.0.0",
        machine_type: Optional[str] = None,
        timestamp: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes complete YANTRAASTRA operational decision cycle:
        1. Validates and resolves unit-compatible machine configuration if horizon is present.
        2. Calculates Latest Safe Start using the formula:
           LSS = Horizon - Duration - Buffer (only when genuine horizon exists).
        3. Evaluates Alert State Machine transitions and escalation channels.
        4. Derives consistent operational status summary agreeing with alert state.
        5. Persists prediction and deadline revision to historical store.
        6. Returns the canonical response dictionary.
        """
        ts = timestamp if timestamp is not None else time.time()
        cal_prob = (
            calibrated_probability
            if calibrated_probability is not None
            else failure_probability
        )
        effective_mid = machine_id or "UNASSIGNED"

        # Case A: Genuine failure horizon is available (PRONOSTIA hours or CNC cycles)
        if horizon_value is not None and horizon_unit is not None and horizon_type != "NOT_SUPPORTED":
            config = self.config_manager.resolve_config(
                machine_id=effective_mid,
                unit=horizon_unit,
                machine_type=machine_type,
            )
            deadline_res = DeadlineEngine.calculate_latest_safe_start(
                failure_horizon=horizon_value,
                horizon_unit=horizon_unit,
                config=config,
            )
            notification = self.state_machine.process_telemetry_event(
                machine_id=effective_mid,
                deadline_result=deadline_res,
                calibrated_risk=cal_prob,
                config=config,
                current_timestamp=ts,
            )
            duration = config.maintenance_duration
            buffer = config.safety_buffer
            lss = deadline_res.latest_safe_start
            lss_unit = horizon_unit.lower()
            safe_win = deadline_res.safe_window_remaining
            is_overdue = deadline_res.is_overdue
            is_buffer_comp = deadline_res.is_buffer_compromised
        else:
            # Case B: Pure tabular failure risk without continuous RUL (e.g., AI4I)
            deadline_res = None
            notification = self.state_machine.process_telemetry_event(
                machine_id=effective_mid,
                deadline_result=None,
                calibrated_risk=cal_prob,
                config=None,
                current_timestamp=ts,
            )
            duration = None
            buffer = None
            lss = None
            lss_unit = None
            safe_win = None
            is_overdue = False
            is_buffer_comp = False

        # Status summary guaranteed to derive strictly from final alert state
        status_summary = AlertStateMachine.generate_status_summary(
            state=notification.current_state,
            deadline_result=deadline_res,
            calibrated_risk=cal_prob,
        )

        # Persist to History Store
        rec = self.history_store.record_prediction(
            machine_id=machine_id,
            model_version=model_version,
            failure_probability=failure_probability,
            calibrated_probability=cal_prob,
            horizon_value=horizon_value,
            horizon_unit=horizon_unit,
            horizon_type=horizon_type,
            maintenance_duration=duration,
            safety_buffer=buffer,
            latest_safe_start=lss,
            safe_window_remaining=safe_win,
            alert_state=notification.current_state.value,
            timestamp=ts,
            metadata=metadata or {},
        )

        return {
            "failure_probability": round(float(failure_probability), 4) if failure_probability is not None else None,
            "calibrated_probability": round(float(cal_prob), 4) if cal_prob is not None else None,
            "horizon_value": round(horizon_value, 4) if horizon_value is not None else None,
            "horizon_unit": horizon_unit.lower() if horizon_unit else None,
            "horizon_type": horizon_type,
            "maintenance_duration": round(duration, 4) if duration is not None else None,
            "safety_buffer": round(buffer, 4) if buffer is not None else None,
            "latest_safe_start": round(lss, 4) if lss is not None else None,
            "latest_safe_start_unit": lss_unit,
            "alert_state": notification.current_state.value,
            "model_version": model_version,
            "prediction_timestamp": ts,
            "is_overdue": is_overdue,
            "is_buffer_compromised": is_buffer_comp,
            "safe_window_remaining": round(safe_win, 4) if safe_win is not None else None,
            "delivery_channels": notification.delivery_channels,
            "deadline_trend": rec.deadline_trend,
            "deadline_revision_delta": rec.deadline_revision_delta,
            "status_summary": status_summary,
        }

    def process_model_prediction(
        self,
        machine_id: str,
        predictor: RULPredictor,
        features: Union[pd.DataFrame, np.ndarray],
        failure_classifier: Optional[Any] = None,
        calibrator: Optional[Any] = None,
        machine_type: Optional[str] = None,
        timestamp: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        High-level wrapper taking trained model artifacts and raw features directly.
        """
        pred_rul = float(predictor.predict(features)[0])

        if failure_classifier is not None:
            if hasattr(failure_classifier, "predict_proba"):
                raw_prob = float(failure_classifier.predict_proba(features)[0][1])
            else:
                raw_prob = float(failure_classifier.predict(features)[0])
        else:
            # RUL-only models do not provide a calibrated failure probability.
            # Do not fabricate one from the predicted RUL.
            raw_prob = None

        if calibrator is not None:
            cal_prob = float(calibrator.predict_proba([[raw_prob]])[0][1])
        else:
            cal_prob = raw_prob

        return self.process_telemetry(
            machine_id=machine_id,
            horizon_value=pred_rul,
            horizon_unit=predictor.horizon_unit,
            horizon_type=predictor.horizon_type,
            failure_probability=raw_prob,
            calibrated_probability=cal_prob,
            model_version=f"{predictor.model_name}:{predictor.version}",
            machine_type=machine_type,
            timestamp=timestamp,
            metadata=metadata,
        )
