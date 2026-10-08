"""
Unit tests for feature engineering across AI4I, CNC Milling, and PRONOSTIA.
"""

import pytest
import pandas as pd
import numpy as np
from ml.features.ai4i_features import AI4IFeatureEngineer
from ml.features.cnc_features import CNCMillingFeatureEngineer
from ml.features.pronostia_features import PronostiaFeatureEngineer


def test_ai4i_feature_engineer():
    df = pd.DataFrame({
        "UDI": [1, 2],
        "Product ID": ["L001", "M002"],
        "Type": ["L", "M"],
        "Air temperature [K]": [300.0, 301.0],
        "Process temperature [K]": [310.0, 311.0],
        "Rotational speed [rpm]": [1500, 1600],
        "Torque [Nm]": [40.0, 45.0],
        "Tool wear [min]": [100, 210],
        "Machine failure": [0, 1],
        "TWF": [0, 1],
        "HDF": [0, 0],
        "PWF": [0, 0],
        "OSF": [0, 0],
        "RNF": [0, 0],
    })

    X, y, modes = AI4IFeatureEngineer.transform(df)

    # Assert identifier and target columns are NOT in X
    assert "UDI" not in X.columns
    assert "Product ID" not in X.columns
    assert "Machine failure" not in X.columns
    assert "TWF" not in X.columns

    # Assert domain features exist
    assert "temp_diff_K" in X.columns
    assert np.isclose(X["temp_diff_K"].iloc[0], 10.0)
    assert "power_watts" in X.columns
    assert "strain_tool_torque" in X.columns
    assert np.isclose(X["strain_tool_torque"].iloc[0], 4000.0)
    assert "type_L" in X.columns
    assert X["type_L"].iloc[0] == 1.0
    assert X["type_L"].iloc[1] == 0.0

    assert len(y) == 2
    assert y.iloc[1] == 1


def test_cnc_feature_engineer_leakage_removal():
    df = pd.DataFrame({
        "FileName": ["cut1.csv", "cut2.csv"],
        "SampleIndex": [1, 2],
        "NumberOfCycle": [10, 11],
        "CycleToFailure": [50, 49],
        "CycleToFailureNormalized": [0.80, 0.20],
        "TollIndex": [2, 2],
        "Vibration_RMS": [0.15, 0.45],
        "Current_RMS": [12.0, 16.5],
    })

    X, y_class, y_cycle_rul, groups = CNCMillingFeatureEngineer.transform(df)

    # Critical Leakage Check: Progression proxies MUST be excluded
    for leak_col in CNCMillingFeatureEngineer.PROGESSION_PROXY_LEAKAGE_COLS:
        assert leak_col not in X.columns

    assert "Vibration_RMS" in X.columns
    assert "Current_RMS" in X.columns
    assert y_class.iloc[0] == 0 # >= 0.75 -> Healthy
    assert y_class.iloc[1] == 3 # < 0.25 -> Severe Wear
    assert y_cycle_rul.iloc[0] == 50
    assert groups[0] == 2


def test_pronostia_feature_engineer():
    df = pd.DataFrame({
        "bearing_id": ["Bearing1_1", "Bearing1_1"],
        "file_idx": [0, 1],
        "window_idx": [0, 0],
        "rul_seconds": [3600.0, 1800.0],
        "rul_norm": [1.0, 0.5],
        "ch_h_rms": [0.55, 0.85],
        "ch_v_rms": [0.42, 0.73],
    })

    X, y_rul_hours, y_rul_norm, groups = PronostiaFeatureEngineer.transform(df)

    assert "bearing_id" not in X.columns
    assert "rul_seconds" not in X.columns
    assert "ch_h_rms" in X.columns
    assert np.isclose(y_rul_hours.iloc[0], 1.0) # 3600 sec = 1.0 hour
    assert np.isclose(y_rul_hours.iloc[1], 0.5) # 1800 sec = 0.5 hour
    assert np.isclose(y_rul_norm.iloc[1], 0.5)
    assert groups[0] == "Bearing1_1"
