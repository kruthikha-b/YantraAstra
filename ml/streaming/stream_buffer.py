"""
YANTRAASTRA Real-Time Streaming Ingestion & Sliding Window Buffer
Enables continuous high-frequency IoT sensor telemetry ingestion (PLC, SCADA, 3D-Printer, Edge sensors).
Computes online statistical features across rolling temporal windows.
"""

from typing import Dict, List, Optional, Any
from collections import deque
import numpy as np
import pandas as pd


class MachineStreamBuffer:
    """Maintains an in-memory sliding window buffer for a single machine's telemetry stream."""

    def __init__(self, machine_id: str, window_size: int = 50):
        self.machine_id = machine_id
        self.window_size = window_size
        self.buffer = deque(maxlen=window_size)
        self.last_timestamp: Optional[Any] = None

    def push(self, reading: Dict[str, Any]) -> None:
        """
        Appends incoming sensor reading to buffer after timestamp ordering check.
        reading: dict containing sensor channels and optional 'timestamp'.
        """
        ts = reading.get("timestamp")
        if ts is not None and self.last_timestamp is not None:
            # Check for non-chronological arrival
            if str(ts) < str(self.last_timestamp):
                # Out of order: still record or raise warning
                pass
        self.last_timestamp = ts
        self.buffer.append(reading)

    def is_ready(self) -> bool:
        """Returns True if buffer has accumulated sufficient readings for feature calculation."""
        return len(self.buffer) >= min(10, self.window_size)

    def compute_features(self, numeric_channels: List[str]) -> Dict[str, float]:
        """
        Calculates online rolling statistical features over current sliding window:
        - Latest raw value
        - Rolling Mean
        - Rolling Standard Deviation
        - Rolling Minimum & Maximum
        - Root Mean Square (RMS)
        - Rate of Change (last - first) / dt
        """
        if not self.buffer:
            raise ValueError(f"Buffer for machine {self.machine_id} is empty.")

        df_win = pd.DataFrame(list(self.buffer))
        features = {"machine_id": self.machine_id, "window_length": len(self.buffer)}

        for ch in numeric_channels:
            if ch not in df_win.columns:
                continue
            series = pd.to_numeric(df_win[ch], errors="coerce").dropna().values
            if len(series) == 0:
                continue

            latest = float(series[-1])
            mean_val = float(np.mean(series))
            std_val = float(np.std(series))
            min_val = float(np.min(series))
            max_val = float(np.max(series))
            rms_val = float(np.sqrt(np.mean(series ** 2)))
            rate_of_change = float(series[-1] - series[0]) / max(1, len(series) - 1)

            features[f"{ch}_latest"] = latest
            features[f"{ch}_rolling_mean"] = mean_val
            features[f"{ch}_rolling_std"] = std_val
            features[f"{ch}_rolling_min"] = min_val
            features[f"{ch}_rolling_max"] = max_val
            features[f"{ch}_rms"] = rms_val
            features[f"{ch}_rate_of_change"] = rate_of_change

        return features

    def clear(self) -> None:
        """Clears the buffer (e.g., following machine reset or maintenance)."""
        self.buffer.clear()
        self.last_timestamp = None
