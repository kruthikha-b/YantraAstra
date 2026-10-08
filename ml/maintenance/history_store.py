"""
YANTRAASTRA Prediction & Deadline History Store
Persists immutable operational predictions, tracking dynamic deadline recalculation,
safe window shrinkage, and timeline revisions.
"""

from typing import Dict, Any, List, Optional
import time
from dataclasses import dataclass, field, asdict
import pandas as pd


@dataclass
class PredictionRecord:
    """
    Immutable historical snapshot of an asset prediction and deadline evaluation.
    """
    prediction_id: str
    prediction_timestamp: float
    machine_id: Optional[str]
    model_version: str
    failure_probability: float
    calibrated_probability: float
    horizon_value: Optional[float]
    horizon_unit: Optional[str]  # 'hours', 'cycles', or None
    horizon_type: str  # 'RUL_HOURS', 'RUL_CYCLES', 'NOT_SUPPORTED'
    maintenance_duration: Optional[float]
    safety_buffer: Optional[float]
    latest_safe_start: Optional[float]
    safe_window_remaining: Optional[float]
    alert_state: str
    previous_latest_safe_start: Optional[float] = None
    deadline_revision_delta: Optional[float] = None
    deadline_trend: Optional[str] = None  # 'shrunk', 'extended', 'stable', 'initial', None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PredictionHistoryStore:
    """
    In-memory and file-serializable repository of historical predictions and deadlines.
    Preserves all historical predictions and tracks dynamic revision trajectories.
    """

    def __init__(self):
        # machine_id -> List[PredictionRecord]
        self._history: Dict[str, List[PredictionRecord]] = {}
        self._counter: int = 0

    def record_prediction(
        self,
        machine_id: Optional[str],
        model_version: str,
        failure_probability: float,
        calibrated_probability: float,
        horizon_value: Optional[float],
        horizon_unit: Optional[str],
        horizon_type: str,
        maintenance_duration: Optional[float],
        safety_buffer: Optional[float],
        latest_safe_start: Optional[float],
        safe_window_remaining: Optional[float],
        alert_state: str,
        timestamp: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PredictionRecord:
        """
        Appends a new prediction to the history, automatically calculating dynamic revision delta.
        """
        self._counter += 1
        ts = timestamp if timestamp is not None else time.time()
        effective_key = machine_id if machine_id is not None else "UNASSIGNED"
        pred_id = f"PRED-{effective_key}-{self._counter:06d}"

        machine_records = self._history.setdefault(effective_key, [])

        if machine_records and latest_safe_start is not None:
            prev_record = machine_records[-1]
            prev_lss = prev_record.latest_safe_start
            if prev_lss is not None:
                delta = round(latest_safe_start - prev_lss, 4)
                if delta < -1e-4:
                    trend = "shrunk"
                elif delta > 1e-4:
                    trend = "extended"
                else:
                    trend = "stable"
            else:
                delta = None
                trend = "initial"
        else:
            prev_lss = None
            delta = None
            trend = "initial" if latest_safe_start is not None else None

        rec = PredictionRecord(
            prediction_id=pred_id,
            prediction_timestamp=ts,
            machine_id=machine_id,
            model_version=model_version,
            failure_probability=round(failure_probability, 4),
            calibrated_probability=round(calibrated_probability, 4),
            horizon_value=round(horizon_value, 4) if horizon_value is not None else None,
            horizon_unit=horizon_unit,
            horizon_type=horizon_type,
            maintenance_duration=round(maintenance_duration, 4) if maintenance_duration is not None else None,
            safety_buffer=round(safety_buffer, 4) if safety_buffer is not None else None,
            latest_safe_start=round(latest_safe_start, 4) if latest_safe_start is not None else None,
            safe_window_remaining=round(safe_window_remaining, 4) if safe_window_remaining is not None else None,
            alert_state=alert_state,
            previous_latest_safe_start=prev_lss,
            deadline_revision_delta=delta,
            deadline_trend=trend,
            metadata=metadata or {},
        )

        machine_records.append(rec)
        return rec

    def get_history(self, machine_id: Optional[str]) -> List[PredictionRecord]:
        key = machine_id if machine_id is not None else "UNASSIGNED"
        return list(self._history.get(key, []))

    def get_all_records(self) -> List[PredictionRecord]:
        all_recs = []
        for recs in self._history.values():
            all_recs.extend(recs)
        return all_recs

    def to_dataframe(self, machine_id: Optional[str] = None) -> pd.DataFrame:
        if machine_id:
            recs = self.get_history(machine_id)
        else:
            recs = self.get_all_records()
        return pd.DataFrame([r.to_dict() for r in recs])
