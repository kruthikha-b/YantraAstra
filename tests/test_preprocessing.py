"""
Unit tests for ScalerPreprocessor and artifact serialization.
"""

import os
import tempfile
import pytest
import pandas as pd
import numpy as np
from ml.preprocessing.base_preprocessor import ScalerPreprocessor


def test_scaler_fit_transform_isolation():
    X_train = pd.DataFrame({
        "feat_a": [10.0, 20.0, 30.0],
        "feat_b": [100.0, 200.0, 300.0]
    })
    X_test = pd.DataFrame({
        "feat_a": [40.0, 50.0],
        "feat_b": [400.0, 500.0]
    })

    scaler = ScalerPreprocessor(method="standard")
    X_train_scaled = scaler.fit_transform(X_train)

    # In train set, mean should be ~0 and std ~1
    assert np.isclose(X_train_scaled["feat_a"].mean(), 0.0)
    assert np.isclose(X_train_scaled["feat_a"].std(ddof=0), 1.0)

    # Transform test set using TRAIN parameters
    X_test_scaled = scaler.transform(X_test)
    # 40 in test should be (40 - 20) / std_train
    expected_z = (40.0 - 20.0) / X_train["feat_a"].std(ddof=0)
    assert np.isclose(X_test_scaled["feat_a"].iloc[0], expected_z)


def test_scaler_save_and_load():
    X_train = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0]})
    scaler = ScalerPreprocessor(method="robust")
    scaler.fit(X_train)

    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "scaler.pkl")
        scaler.save(path)
        assert os.path.exists(path)

        loaded_scaler = ScalerPreprocessor.load(path)
        assert loaded_scaler.is_fitted is True
        assert loaded_scaler.feature_names == ["x"]

        val = pd.DataFrame({"x": [3.0]})
        scaled = loaded_scaler.transform(val)
        # Median is 3.0, so scaled should be 0.0
        assert np.isclose(scaled["x"].iloc[0], 0.0)
