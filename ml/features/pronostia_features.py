"""
YANTRAASTRA Feature Engineering: PRONOSTIA (FEMTO-ST) Bearing Dataset
Processes run-to-failure continuous vibration features for genuine RUL regression.
Preserves true physical hours and seconds without synthetic fabrication.
"""

from typing import Tuple, List
import numpy as np
import pandas as pd


class PronostiaFeatureEngineer:
    """Feature engineering and target extractor for PRONOSTIA bearing run-to-failure dataset."""

    METADATA_TARGET_COLS = [
        "bearing_id",
        "file_idx",
        "window_idx",
        "rul_seconds",
        "rul_norm",
    ]

    @classmethod
    def transform(
        cls, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.Series, pd.Series, np.ndarray]:
        """
        Transforms raw PRONOSTIA dataframe:
        Returns:
            X: Clean vibration DSP feature matrix
            y_rul_hours: Continuous RUL regression target in HOURS (rul_seconds / 3600.0)
            y_rul_norm: Normalized Health Index regression target in [0, 1]
            groups: Bearing IDs (bearing_id) for run-to-failure group splits
        """
        groups = df["bearing_id"].values
        y_rul_hours = (df["rul_seconds"] / 3600.0).astype(float)
        y_rul_hours.name = "rul_hours"
        y_rul_norm = df["rul_norm"].astype(float)
        y_rul_norm.name = "rul_norm"

        # Features are all DSP & statistical channels
        feature_cols = [c for c in df.columns if c not in cls.METADATA_TARGET_COLS]
        X = df[feature_cols].copy()

        return X, y_rul_hours, y_rul_norm, groups
