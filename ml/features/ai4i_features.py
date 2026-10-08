"""
YANTRAASTRA Feature Engineering: AI4I 2020 Tabular Dataset
Generates physically grounded domain features capturing known mechanical failure equations.
Strictly forbids generating fabricated timestamps or artificial RUL.
"""

from typing import Tuple, List
import numpy as np
import pandas as pd


class AI4IFeatureEngineer:
    """Feature engineering pipeline for the AI4I 2020 Predictive Maintenance Dataset."""

    RAW_SENSOR_COLS = [
        "Air temperature [K]",
        "Process temperature [K]",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "Tool wear [min]",
    ]

    ENGINEERED_FEATURE_NAMES = [
        "temp_diff_K",
        "power_watts",
        "strain_tool_torque",
        "power_to_speed_ratio",
        "temp_ratio",
        "type_L",
        "type_M",
        "type_H",
    ]

    @classmethod
    def transform_features(cls, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transforms raw AI4I sensor features into domain-engineered physical interaction matrix.
        Can be called during online inference without target labels.
        """
        X = pd.DataFrame(index=df.index)

        # 1. Preserve verified raw sensor features
        for col in cls.RAW_SENSOR_COLS:
            X[col] = df[col].astype(float)

        # 2. Temperature difference (Heat Dissipation Failure driver)
        X["temp_diff_K"] = (
            df["Process temperature [K]"] - df["Air temperature [K]"]
        ).astype(float)

        # 3. Mechanical Power in Watts (P = tau * omega) (Power Failure driver)
        omega = df["Rotational speed [rpm]"] * (2.0 * np.pi / 60.0)
        X["power_watts"] = (df["Torque [Nm]"] * omega).astype(float)

        # 4. Overstrain factor (Tool wear * Torque) (Overstrain Failure driver)
        X["strain_tool_torque"] = (
            df["Tool wear [min]"] * df["Torque [Nm]"]
        ).astype(float)

        # 5. Power-to-speed ratio
        X["power_to_speed_ratio"] = (
            X["power_watts"] / (df["Rotational speed [rpm]"] + 1e-6)
        ).astype(float)

        # 6. Thermal expansion ratio
        X["temp_ratio"] = (
            df["Process temperature [K]"] / (df["Air temperature [K]"] + 1e-6)
        ).astype(float)

        # 7. Type one-hot encoding (L, M, H quality variants)
        X["type_L"] = (df["Type"] == "L").astype(float)
        X["type_M"] = (df["Type"] == "M").astype(float)
        X["type_H"] = (df["Type"] == "H").astype(float)

        return X

    @classmethod
    def transform(cls, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
        """
        Transforms raw AI4I dataframe into:
        1. Feature matrix X (raw + physical domain interactions)
        2. Binary failure target y (Machine failure)
        3. Multilabel failure modes df_modes (TWF, HDF, PWF, OSF, RNF)

        Ensures identifiers (UDI, Product ID) and targets are strictly excluded from X.
        """
        X = cls.transform_features(df)

        # Targets
        y = df["Machine failure"].astype(int)
        modes = df[["TWF", "HDF", "PWF", "OSF", "RNF"]].astype(int)

        return X, y, modes


    @classmethod
    def get_feature_names(cls) -> List[str]:
        """Returns the full list of output feature column names."""
        return cls.RAW_SENSOR_COLS + cls.ENGINEERED_FEATURE_NAMES
