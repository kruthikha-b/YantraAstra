"""
YANTRAASTRA Alert State Machine and Escalation Engine
Implements multi-state monitoring (GREEN, YELLOW, ORANGE, RED, OVERDUE),
notification channel routing, cooldown, deduplication, and hysteresis.
Ensures status summary strictly agrees with alert state.
"""

from typing import Dict, Any, Optional, List
from enum import Enum
import time
from dataclasses import dataclass, field
from ml.maintenance.config import AssetMaintenanceConfig
from ml.maintenance.deadline_engine import DeadlineResult


class AlertState(str, Enum):
    GREEN = "GREEN"        # Nominal / Monitor
    YELLOW = "YELLOW"      # Plan Maintenance
    ORANGE = "ORANGE"      # Warning
    RED = "RED"            # Critical
    OVERDUE = "OVERDUE"    # Immediate Action Required


DELIVERY_CHANNELS = {
    AlertState.GREEN: ["IN_APP"],
    AlertState.YELLOW: ["IN_APP", "EMAIL"],
    AlertState.ORANGE: ["IN_APP", "EMAIL", "SMS"],
    AlertState.RED: ["IN_APP", "EMAIL", "SMS"],
    AlertState.OVERDUE: ["IN_APP", "EMAIL", "SMS", "HIGH_PRIORITY_PAGER"],
}


@dataclass
class AlertNotification:
    """
    Representation of an alert event triggered by the engine.
    """
    machine_id: str
    previous_state: Optional[AlertState]
    current_state: AlertState
    delivery_channels: List[str]
    safe_window_remaining: Optional[float]
    calibrated_risk: float
    unit: Optional[str]
    timestamp: float
    is_escalation: bool
    is_suppressed: bool
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "machine_id": self.machine_id,
            "previous_state": self.previous_state.value if self.previous_state else None,
            "current_state": self.current_state.value,
            "delivery_channels": self.delivery_channels,
            "safe_window_remaining": round(self.safe_window_remaining, 4) if self.safe_window_remaining is not None else None,
            "calibrated_risk": round(self.calibrated_risk, 4),
            "unit": self.unit,
            "timestamp": self.timestamp,
            "is_escalation": self.is_escalation,
            "is_suppressed": self.is_suppressed,
            "message": self.message,
        }


class AlertStateMachine:
    """
    State machine evaluating machine alert transitions and alert dispatches.
    Includes state cooldown and deduplication to avoid alert fatigue.
    """

    STATE_SEVERITY = {
        AlertState.GREEN: 0,
        AlertState.YELLOW: 1,
        AlertState.ORANGE: 2,
        AlertState.RED: 3,
        AlertState.OVERDUE: 4,
    }

    def __init__(self, cooldown_seconds: float = 3600.0):
        self.cooldown_seconds = cooldown_seconds
        # machine_id -> {"last_state": AlertState, "last_timestamp": float}
        self.machine_state_history: Dict[str, Dict[str, Any]] = {}

    def evaluate_state(
        self,
        deadline_result: Optional[DeadlineResult],
        calibrated_risk: Optional[float],
        config: Optional[AssetMaintenanceConfig] = None,
    ) -> AlertState:
        """
        Determines the appropriate alert state based on remaining safe window,
        overdue condition, and calibrated failure risk.
        """
        if deadline_result is not None and deadline_result.is_overdue:
            return AlertState.OVERDUE

        if deadline_result is not None and config is not None:
            safe_window = deadline_result.safe_window_remaining

            # Horizon-driven mode (CNC / PRONOSTIA).
            # When a genuine RUL horizon exists, alert severity is determined
            # by the remaining safe maintenance window. No failure probability
            # is fabricated or required.
            if safe_window <= config.red_threshold:
                return AlertState.RED
            elif safe_window <= config.orange_threshold:
                return AlertState.ORANGE
            elif safe_window <= config.yellow_threshold:
                return AlertState.YELLOW
            else:
                return AlertState.GREEN
        else:
            # Evaluated purely on calibrated risk when time horizon is unavailable
            if calibrated_risk >= 0.85:
                return AlertState.RED
            elif calibrated_risk >= 0.70:
                return AlertState.ORANGE
            elif calibrated_risk >= 0.50:
                return AlertState.YELLOW
            else:
                return AlertState.GREEN

    @staticmethod
    def generate_status_summary(
        state: AlertState,
        deadline_result: Optional[DeadlineResult],
        calibrated_risk: Optional[float],
    ) -> str:
        """
        Derives an operational status summary that always strictly agrees with the alert state.
        """
        risk_str = f"{calibrated_risk:.2%}" if calibrated_risk is not None else "N/A"
        if deadline_result is not None and deadline_result.safe_window_remaining is not None:
            sw = deadline_result.safe_window_remaining
            unit = deadline_result.unit
            if state == AlertState.OVERDUE:
                return f"OVERDUE: Safe start deadline expired. Immediate shutdown or emergency intervention required."
            elif state == AlertState.RED:
                return f"RED: Critical state. Latest Safe Start is in {sw:.2f} {unit}. Immediate maintenance action is recommended."
            elif state == AlertState.ORANGE:
                return f"ORANGE: Warning. Latest Safe Start is in {sw:.2f} {unit}. Active maintenance preparation advised."
            elif state == AlertState.YELLOW:
                return f"YELLOW: Plan Maintenance. Latest Safe Start is in {sw:.2f} {unit}."
            else:
                return f"GREEN: Machine is currently within the nominal monitoring state (Latest Safe Start in {sw:.2f} {unit})."
        else:
            if state == AlertState.OVERDUE:
                return f"OVERDUE: Critical breakdown threshold breached. Immediate intervention required."
            elif state == AlertState.RED:
                return f"RED: Critical failure risk detected ({risk_str}). Immediate maintenance action is recommended. (Continuous RUL horizon unavailable on this asset)."
            elif state == AlertState.ORANGE:
                return f"ORANGE: Warning. Elevated failure risk ({risk_str}). Maintenance preparation advised. (Continuous RUL horizon unavailable on this asset)."
            elif state == AlertState.YELLOW:
                return f"YELLOW: Plan Maintenance. Elevated failure risk ({risk_str}). (Continuous RUL horizon unavailable on this asset)."
            else:
                return f"GREEN: Machine is currently within the nominal monitoring state (failure risk: {risk_str})."

    def process_telemetry_event(
        self,
        machine_id: str,
        deadline_result: Optional[DeadlineResult],
        calibrated_risk: float,
        config: Optional[AssetMaintenanceConfig] = None,
        current_timestamp: Optional[float] = None,
    ) -> AlertNotification:
        """
        Processes telemetry output, determines state transitions, and creates
        a notification event with deduplication and cooldown logic.
        """
        ts = current_timestamp if current_timestamp is not None else time.time()
        new_state = self.evaluate_state(deadline_result, calibrated_risk, config)

        prev_info = self.machine_state_history.get(machine_id, None)
        prev_state = prev_info["last_state"] if prev_info else None
        last_alert_time = prev_info["last_timestamp"] if prev_info else 0.0

        prev_severity = self.STATE_SEVERITY[prev_state] if prev_state else -1
        new_severity = self.STATE_SEVERITY[new_state]

        is_escalation = new_severity > prev_severity
        state_changed = prev_state != new_state
        time_since_last = ts - last_alert_time

        # Suppression logic
        is_suppressed = False
        if not state_changed and time_since_last < self.cooldown_seconds:
            is_suppressed = True

        channels = DELIVERY_CHANNELS[new_state]
        sw = deadline_result.safe_window_remaining if deadline_result else None
        unit = deadline_result.unit if deadline_result else None

        risk_str = f"{calibrated_risk:.2%}" if calibrated_risk is not None else "N/A"
        if is_escalation:
            window_str = f"Safe start window: {sw:.2f} {unit}. " if sw is not None and unit else "(Continuous horizon unavailable). "
            msg = (
                f"ALERT ESCALATED to {new_state.value} for {machine_id}. {window_str}"
                f"Calibrated Risk: {risk_str}. Dispatching to {channels}."
            )
        elif state_changed:
            window_str = f"Safe window: {sw:.2f} {unit}." if sw is not None and unit else "(Continuous horizon unavailable)."
            msg = f"Alert changed to {new_state.value} for {machine_id}. {window_str}"
        elif is_suppressed:
            msg = f"Alert {new_state.value} active for {machine_id} (Notification suppressed: cooldown active)."
        else:
            msg = f"Alert {new_state.value} active for {machine_id} (Periodic reminder dispatched)."

        if not is_suppressed:
            self.machine_state_history[machine_id] = {
                "last_state": new_state,
                "last_timestamp": ts,
            }
        else:
            self.machine_state_history.setdefault(machine_id, {})["last_state"] = new_state

        return AlertNotification(
            machine_id=machine_id,
            previous_state=prev_state,
            current_state=new_state,
            delivery_channels=channels if not is_suppressed else [],
            safe_window_remaining=sw,
            calibrated_risk=calibrated_risk,
            unit=unit,
            timestamp=ts,
            is_escalation=is_escalation,
            is_suppressed=is_suppressed,
            message=msg,
        )
