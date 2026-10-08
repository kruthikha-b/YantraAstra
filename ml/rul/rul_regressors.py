"""
YANTRAASTRA RUL Regressors and Model Wrappers
Provides reproducible regression model architectures for Remaining Useful Life (RUL)
and cycle-based degradation prediction.
"""

from typing import Dict, Any, Optional, List
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor


def get_rul_regressors(random_state: int = 42) -> Dict[str, Any]:
    """
    Returns candidate regression architectures for PRONOSTIA (hours)
    and CNC Milling (cycles) Remaining Useful Life modeling.
    """
    return {
        "Random_Forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=12,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=random_state,
            n_jobs=-1,
        ),
        "XGBoost": XGBRegressor(
            n_estimators=150,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=random_state,
            n_jobs=-1,
        ),
        "LightGBM": LGBMRegressor(
            n_estimators=150,
            max_depth=6,
            num_leaves=31,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=random_state,
            n_jobs=-1,
            verbose=-1,
        ),
    }


class RULPredictor:
    """
    Production/Research wrapper for RUL models with explicit unit enforcement,
    non-negative output clipping, and input feature verification.
    """

    VALID_UNITS = {"hours", "cycles"}
    VALID_TYPES = {"RUL_HOURS", "RUL_CYCLES", "FAILURE_WINDOW"}

    def __init__(
        self,
        model: Any,
        horizon_type: str,
        horizon_unit: str,
        feature_names: Optional[List[str]] = None,
        model_name: str = "RUL_Model",
        version: str = "1.0.0",
    ):
        if horizon_unit not in self.VALID_UNITS:
            raise ValueError(f"Invalid horizon_unit '{horizon_unit}'. Must be one of {self.VALID_UNITS}")
        if horizon_type not in self.VALID_TYPES:
            raise ValueError(f"Invalid horizon_type '{horizon_type}'. Must be one of {self.VALID_TYPES}")

        self.model = model
        self.horizon_type = horizon_type
        self.horizon_unit = horizon_unit
        self.feature_names = feature_names
        self.model_name = model_name
        self.version = version

    def predict(self, X: Any, clip_min: float = 0.0) -> np.ndarray:
        """
        Generates RUL predictions, ensuring non-negative physical values.
        """
        if isinstance(X, pd.DataFrame):
            if self.feature_names is not None:
                missing = [col for col in self.feature_names if col not in X.columns]
                if missing:
                    raise ValueError(f"Input DataFrame is missing required features: {missing}")
                X_mat = X[self.feature_names].values
            else:
                X_mat = X.values
        else:
            X_mat = np.asarray(X)

        raw_preds = self.model.predict(X_mat)
        # Remaining useful life is strictly non-negative
        clipped_preds = np.clip(raw_preds, a_min=clip_min, a_max=None)
        return clipped_preds

    def save(self, filepath: str) -> None:
        """Saves predictor artifact to disk."""
        joblib.dump(self, filepath)

    @classmethod
    def load(cls, filepath: str) -> "RULPredictor":
        """Loads predictor artifact from disk."""
        loaded = joblib.load(filepath)
        if not isinstance(loaded, cls):
            raise TypeError(f"Loaded object is not an instance of {cls.__name__}")
        return loaded
