"""
YANTRAASTRA Unit-Safe Maintenance Deadline Engine
Implements the core time-aware formulation:
Latest Safe Start = Failure Horizon - Maintenance Duration - Safety Buffer

Enforces strict unit consistency (HOURS vs CYCLES) and non-negative safe window constraints.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from ml.maintenance.config import AssetMaintenanceConfig


@dataclass
class DeadlineResult:
    """
    Structured outcome of the Latest Safe Start calculation.
    """
    failure_horizon: float
    maintenance_duration: float
    safety_buffer: float
    latest_safe_start: float
    unit: str  # 'hours' or 'cycles'
    is_overdue: bool
    is_buffer_compromised: bool
    safe_window_remaining: float
    status_summary: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "failure_horizon": round(self.failure_horizon, 4),
            "maintenance_duration": round(self.maintenance_duration, 4),
            "safety_buffer": round(self.safety_buffer, 4),
            "latest_safe_start": round(self.latest_safe_start, 4),
            "unit": self.unit,
            "is_overdue": self.is_overdue,
            "is_buffer_compromised": self.is_buffer_compromised,
            "safe_window_remaining": round(self.safe_window_remaining, 4),
            "status_summary": self.status_summary,
        }


class DeadlineEngine:
    """
    Engine for evaluating operational maintenance start deadlines.
    Guarantees unit safety and handles horizon <= duration + buffer edge cases.
    """

    @staticmethod
    def calculate_latest_safe_start(
        failure_horizon: float,
        horizon_unit: str,
        config: AssetMaintenanceConfig,
    ) -> DeadlineResult:
        """
        Calculates the Latest Safe Start for maintenance intervention:
        Latest Safe Start = Failure Horizon - Maintenance Duration - Safety Buffer

        Args:
            failure_horizon: Predicted time/cycles until asset failure.
            horizon_unit: Unit of horizon ('hours' or 'cycles').
            config: Asset maintenance configuration containing duration and buffer.

        Returns:
            DeadlineResult detailing the calculated deadline and operational flags.
        """
        # Strict unit check
        if horizon_unit.lower() != config.unit.lower():
            raise ValueError(
                f"Incompatible units: failure horizon is in '{horizon_unit}', "
                f"but maintenance config requires '{config.unit}'. Unit conversion forbidden."
            )

        duration = config.maintenance_duration
        buffer = config.safety_buffer

        raw_lss = failure_horizon - duration - buffer
        raw_deadline_without_buffer = failure_horizon - duration

        # Check edge cases
        if raw_deadline_without_buffer <= 0:
            # Asset will fail before or during maintenance completion
            is_overdue = True
            is_buffer_compromised = True
            safe_window = 0.0
            summary = (
                f"CRITICAL OVERDUE: Failure horizon ({failure_horizon:.2f} {horizon_unit}) is less than "
                f"required maintenance duration ({duration:.2f} {horizon_unit}). Safe start deadline expired."
            )
        elif raw_lss <= 0:
            # Horizon is greater than duration, but safety buffer is eroded
            is_overdue = True
            is_buffer_compromised = True
            safe_window = 0.0
            summary = (
                f"URGENT BUFFER COMPROMISED: Failure horizon ({failure_horizon:.2f} {horizon_unit}) permits "
                f"maintenance ({duration:.2f} {horizon_unit}), but exhausts safety buffer ({buffer:.2f} {horizon_unit})."
            )
        else:
            is_overdue = False
            is_buffer_compromised = False
            safe_window = raw_lss
            summary = (
                f"NOMINAL: Latest safe start is in {raw_lss:.2f} {horizon_unit} "
                f"(Duration: {duration:.2f}, Buffer: {buffer:.2f})."
            )

        return DeadlineResult(
            failure_horizon=failure_horizon,
            maintenance_duration=duration,
            safety_buffer=buffer,
            latest_safe_start=raw_lss,
            unit=horizon_unit.lower(),
            is_overdue=is_overdue,
            is_buffer_compromised=is_buffer_compromised,
            safe_window_remaining=safe_window,
            status_summary=summary,
        )
