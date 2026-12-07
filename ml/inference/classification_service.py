"""
YANTRAASTRA Production Classification Inference Service
Deterministic, leakage-safe inference pipeline for machine failure risk.
Performs schema validation, training-time feature engineering, scaling,
raw model prediction, and empirical probability calibration.
"""

from typing import Dict, Any, Optional, Union, List
import os
import time
import joblib
import numpy as np
import pandas as pd

from ml.preprocessing.base_preprocessor import ScalerPreprocessor
from ml.features.ai4i_features import AI4IFeatureEngineer
from ml.inference.model_registry import default_model_registry, ModelMetadata


class ProductionClassifierService:
    """
    Production inference service for asset failure probability prediction.
    Strictly validates input physical ranges and applies verified calibration.
    """

    REQUIRED_RAW_FIELDS = {
        "Type": ["L", "M", "H"],
        "Air temperature [K]": (270.0, 350.0),
        "Process temperature [K]": (270.0, 350.0),
        "Rotational speed [rpm]": (500.0, 5000.0),
        "Torque [Nm]": (0.0, 150.0),
        "Tool wear [min]": (0.0, 400.0),
    }

    def __init__(
        self,
        model_id: str = "ai4i_lgbm_classifier_v1",
        model_path: Optional[str] = None,
        scaler_path: Optional[str] = None,
        calibrator_path: Optional[str] = None,
        decision_threshold: float = 0.50,
    ):
        self.registry = default_model_registry
        self.metadata: ModelMetadata = self.registry.get_model_metadata(model_id)
        self.decision_threshold = decision_threshold

        m_path = model_path or self.metadata.model_artifact
        s_path = scaler_path or self.metadata.preprocessing_artifact
        c_path = calibrator_path or self.metadata.calibration_artifact

        if not os.path.exists(m_path):
            raise FileNotFoundError(f"Model artifact not found at {m_path}")
        if not os.path.exists(s_path):
            raise FileNotFoundError(f"Scaler artifact not found at {s_path}")
        if c_path and not os.path.exists(c_path):
            raise FileNotFoundError(f"Calibrator artifact not found at {c_path}")

        self.model = joblib.load(m_path)
        self.scaler = ScalerPreprocessor.load(s_path)
        self.calibrator = joblib.load(c_path) if c_path else None

    def validate_raw_input(self, data: Dict[str, Any]) -> None:
        """
        Validates telemetry record schema and physical reasonableness.
        Rejects missing fields and out-of-range sensor measurements without fabricating values.
        """
        from ml.preprocessing.column_normalizer import ColumnNormalizer
        norm_data = ColumnNormalizer.normalize_dict(data)
        data.update(norm_data)

        for field_name, rule in self.REQUIRED_RAW_FIELDS.items():
            if field_name not in data or data[field_name] is None:
                raise ValueError(f"Missing required sensor input: '{field_name}'. Silent imputation is forbidden.")

            val = data[field_name]
            if isinstance(rule, list):
                if str(val).upper() not in rule:
                    raise ValueError(f"Invalid categorical value '{val}' for '{field_name}'. Expected one of {rule}.")
            elif isinstance(rule, tuple):
                try:
                    num_val = float(val)
                except (ValueError, TypeError):
                    raise ValueError(f"Value for '{field_name}' must be numeric, got {type(val).__name__}: {val}")

                min_val, max_val = rule
                if not (min_val <= num_val <= max_val):
                    raise ValueError(
                        f"Sensor reading '{field_name}' = {num_val} is physically invalid. Expected [{min_val}, {max_val}]."
                    )

    def preprocess_telemetry(self, raw_input: Union[Dict[str, Any], pd.DataFrame]) -> pd.DataFrame:
        """
        Validates raw telemetry, computes domain physical features, and applies fitted scaler.
        """
        if isinstance(raw_input, dict):
            self.validate_raw_input(raw_input)
            df_raw = pd.DataFrame([raw_input])
        elif isinstance(raw_input, pd.DataFrame):
            for _, row in raw_input.iterrows():
                self.validate_raw_input(row.to_dict())
            df_raw = raw_input.copy()
        else:
            raise TypeError(f"Expected dict or pd.DataFrame, got {type(raw_input).__name__}")

        # Domain feature engineering
        X_feat = AI4IFeatureEngineer.transform_features(df_raw)

        # Training-time scaling
        X_scaled = self.scaler.transform(X_feat)
        return X_scaled

    def predict(
        self,
        raw_telemetry: Union[Dict[str, Any], pd.DataFrame],
        timestamp: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Generates raw and calibrated failure probabilities with model metadata.
        """
        ts = timestamp if timestamp is not None else time.time()
        X_scaled = self.preprocess_telemetry(raw_telemetry)

        # 1. Raw failure probability
        raw_prob = float(self.model.predict_proba(X_scaled.values)[:, 1][0])

        # 2. Calibrated failure probability
        if self.calibrator is not None:
            cal_prob = float(self.calibrator.predict_proba(X_scaled)[0])
            # Strict safety clip to [0, 1]
            cal_prob = float(np.clip(cal_prob, 0.0, 1.0))
        else:
            cal_prob = raw_prob

        is_failure = cal_prob >= self.decision_threshold

        return {
            "failure_probability_raw": round(raw_prob, 4),
            "failure_probability_calibrated": round(cal_prob, 4),
            "is_failure_predicted": bool(is_failure),
            "decision_threshold": self.decision_threshold,
            "model_id": self.metadata.model_id,
            "model_name": self.metadata.model_name,
            "model_version": self.metadata.version,
            "calibration_method": self.metadata.calibration_method,
            "timestamp": ts,
            "engineered_features": {
                k: round(float(v), 4) for k, v in X_scaled.iloc[0].to_dict().items()
            },
        }
