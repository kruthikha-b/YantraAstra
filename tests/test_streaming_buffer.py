"""
Unit tests for MachineStreamBuffer sliding window online feature extraction.
"""

import pytest
import numpy as np
from ml.streaming.stream_buffer import MachineStreamBuffer


def test_streaming_buffer_rolling_features():
    buffer = MachineStreamBuffer(machine_id="CNC-001", window_size=5)

    assert buffer.is_ready() is False

    # Push 5 sequential sensor readings
    for i in range(1, 6):
        buffer.push({
            "timestamp": f"2026-10-08T07:00:0{i}Z",
            "spindle_vibration": float(i),
            "current_amps": float(i * 10),
        })

    assert buffer.is_ready() is True

    features = buffer.compute_features(
        numeric_channels=["spindle_vibration", "current_amps"]
    )

    assert features["machine_id"] == "CNC-001"
    assert features["window_length"] == 5
    assert features["spindle_vibration_latest"] == 5.0
    assert np.isclose(features["spindle_vibration_rolling_mean"], 3.0)
    assert features["spindle_vibration_rolling_min"] == 1.0
    assert features["spindle_vibration_rolling_max"] == 5.0
    # Rate of change: (5 - 1) / (5 - 1) = 1.0
    assert np.isclose(features["spindle_vibration_rate_of_change"], 1.0)

    # Test buffer clearing on maintenance reset
    buffer.clear()
    assert len(buffer.buffer) == 0
    assert buffer.is_ready() is False
