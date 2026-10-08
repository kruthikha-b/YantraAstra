"""
YANTRAASTRA Feature Engineering: CNC Milling Dataset
Enforces strict target leakage removal (Shen et al. 2026 Table 9).
Preserves cycle-based units for degradation targets without artificial conversion to hours.
"""

from typing import Tuple, List, Dict
import numpy as np
import pandas as pd


class CNCMillingFeatureEngineer:
    """Feature engineering and target constructor for CNC Milling TCM dataset."""

    # Progression variables that MUST BE REMOVED to prevent trivial target leakage
    PROGESSION_PROXY_LEAKAGE_COLS = [
        "FileName",
        "SampleIndex",
        "NumberOfCycle",
        "CycleToFailure",
        "CycleToFailureNormalized",
        "TollIndex",  # Physical tool ID is kept for group splitting, removed from features
    ]

    @classmethod
    def construct_tool_condition_classes(cls, cycle_to_failure_norm: pd.Series) -> pd.Series:
        """
        Maps normalized remaining cycle fraction into 4 ISO wear stages:
        0: Healthy (>= 0.75 remaining fraction)
        1: Slight Wear (0.50 <= fraction < 0.75)
        2: Moderate Wear (0.25 <= fraction < 0.50)
        3: Severe Wear (< 0.25 remaining fraction, end-of-life)
        """
        classes = np.zeros(len(cycle_to_failure_norm), dtype=int)
        classes[(cycle_to_failure_norm >= 0.50) & (cycle_to_failure_norm < 0.75)] = 1
        classes[(cycle_to_failure_norm >= 0.25) & (cycle_to_failure_norm < 0.50)] = 2
        classes[cycle_to_failure_norm < 0.25] = 3
        return pd.Series(classes, index=cycle_to_failure_norm.index, name="tool_condition_class")

    @classmethod
    def transform(
        cls, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.Series, pd.Series, np.ndarray]:
        """
        Transforms raw CNC milling dataframe:
        Returns:
            X: Clean sensor & cutting process feature matrix (leakage variables removed)
            y_class: 4-class tool condition classification target (0: Healthy to 3: Severe)
            y_cycle_rul: Regression target in CYCLES (CycleToFailure)
            groups: Tool IDs (TollIndex) for Leave-One-Tool-Out group splitting
        """
        # Save group identifier and targets
        groups = df["TollIndex"].values
        cycle_rul = df["CycleToFailure"].astype(float)
        cycle_norm = df["CycleToFailureNormalized"].astype(float)
        y_class = cls.construct_tool_condition_classes(cycle_norm)

        # Drop progression-proxy leakage columns
        feature_cols = [c for c in df.columns if c not in cls.PROGESSION_PROXY_LEAKAGE_COLS]
        X = df[feature_cols].copy()

        # Handle numeric casting for process variables if needed
        for col in X.columns:
            if X[col].dtype == object or isinstance(X[col].iloc[0], str):
                # If numeric values with comma decimals exist
                X[col] = (
                    X[col]
                    .astype(str)
                    .str.replace(",", ".")
                    .astype(float)
                )

        return X, y_class, cycle_rul, groups
