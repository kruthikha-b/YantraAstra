"""
YANTRAASTRA Production CNC Feature Extraction.

Reconstructs the exact 125-feature contract used by the trained
CNC XGBoost RUL model.

120 sensor statistics:
    20 channels × [min, max, mean, std, skew, kurtosis]

5 process features:
    MillingToolType
    ADOC
    RDOC
    HardnessMean
    ToolHolderLength
"""

from typing import Dict, Any, Iterable, List
import pandas as pd


STATISTICS = [
    "min",
    "max",
    "mean",
    "std",
    "skew",
    "kurtosis",
]

PROCESS_FEATURES = [
    "MillingToolType",
    "ADOC",
    "RDOC",
    "HardnessMean",
    "ToolHolderLength",
]


class CNCProductionFeatureExtractor:
    """Build the exact feature schema expected by the CNC RUL model."""

    @classmethod
    def feature_names(cls) -> List[str]:
        """Return the exact 125 feature names in training order."""

        # These are the actual 20 sensor channels in the CNC dataset.
        channels = [
            "Accelerometer - Spindle +Y",
            "Accelerometer - Spindle -Z",
            "Accelerometer - Spindle -X",
            "Accelerometer - X Driving axle +Z",
            "Accelerometer - X Driving axle -X",
            "Accelerometer - Y Driving axle +Z",
            "Accelerometer - Y Driving axle +Y",
            "Accelerometer - Y Driving axle -X",
            "Current - Spindle L1",
            "Current - Spindle L2",
            "Current - Spindle L3",
            "Current - Driving axle X L1",
            "Current - Driving axle X L2",
            "Current - Driving axle X L3",
            "Current - Driving axle Y L1",
            "Current - Driving axle Y L2",
            "Current - Driving axle Y L3",
            "Current - Driving axle Z L1",
            "Current - Driving axle Z L2",
            "Current - Driving axle Z L3",
        ]

        names = []

        # IMPORTANT:
        # Dataset/model ordering is statistic-first:
        # all 20 min features, then all 20 max features, etc.
        for statistic in STATISTICS:
            for channel in channels:
                names.append(f"{channel} - {statistic}")

        names.extend(PROCESS_FEATURES)

        if len(names) != 125:
            raise RuntimeError(
                f"Invalid CNC feature schema: {len(names)} features; "
                "expected 125."
            )

        return names

    @classmethod
    def transform(
        cls,
        readings: Iterable[Dict[str, Any]],
        process_metadata: Dict[str, Any],
    ) -> pd.DataFrame:
        """
        Convert a rolling window of raw CNC sensor readings into
        exactly the 125 features used during model training.
        """

        readings = list(readings)

        if not readings:
            raise ValueError("CNC telemetry window is empty.")

        df = pd.DataFrame(readings)

        feature_names = cls.feature_names()

        # Recover the 20 base sensor channels from the feature contract.
        sensor_channels = []

        for name in feature_names[:120]:
            channel = name.rsplit(" - ", 1)[0]

            if channel not in sensor_channels:
                sensor_channels.append(channel)

        if len(sensor_channels) != 20:
            raise RuntimeError(
                f"Expected 20 CNC sensor channels, "
                f"found {len(sensor_channels)}."
            )

        missing_channels = [
            channel
            for channel in sensor_channels
            if channel not in df.columns
        ]

        if missing_channels:
            raise ValueError(
                "Missing CNC sensor channels: "
                + ", ".join(missing_channels)
            )

        result = {}

        for statistic in STATISTICS:
            for channel in sensor_channels:

                values = pd.to_numeric(
                    df[channel],
                    errors="coerce",
                ).dropna()

                if values.empty:
                    raise ValueError(
                        f"No valid numeric readings for '{channel}'."
                    )

                if statistic == "min":
                    value = values.min()

                elif statistic == "max":
                    value = values.max()

                elif statistic == "mean":
                    value = values.mean()

                elif statistic == "std":
                    value = values.std(ddof=1)

                elif statistic == "skew":
                    value = values.skew()

                elif statistic == "kurtosis":
                    value = values.kurt()

                else:
                    raise ValueError(
                        f"Unsupported statistic: {statistic}"
                    )

                # A one-sample window cannot calculate std/skew/kurtosis.
                # This prevents NaN from reaching the production model.
                if pd.isna(value):
                    value = 0.0

                result[f"{channel} - {statistic}"] = float(value)

        # Process/context features are required by the trained model.
        for feature_name in PROCESS_FEATURES:

            if feature_name not in process_metadata:
                raise ValueError(
                    f"Missing CNC process metadata: {feature_name}"
                )

            value = process_metadata[feature_name]

            if isinstance(value, str):
                value = value.replace(",", ".")

            result[feature_name] = float(value)

        output = pd.DataFrame(
            [[result[name] for name in feature_names]],
            columns=feature_names,
        )

        if output.shape != (1, 125):
            raise RuntimeError(
                f"CNC feature extraction produced {output.shape}; "
                "expected (1, 125)."
            )

        return output
