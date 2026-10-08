"""
YANTRAASTRA Probability Calibration Suite
Evaluates and fits Platt Sigmoid and Isotonic probability calibrators.
Computes Brier score, Expected Calibration Error (ECE), and reliability curves.
"""

from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import brier_score_loss
from ml.evaluation.metrics import compute_ece


class ModelCalibrator:
    """Wraps pre-fitted base models or ensembles with fitted probability calibration."""

    def __init__(self, method: str = "sigmoid"):
        """method: 'sigmoid' (Platt scaling) or 'isotonic'"""
        self.method = method
        self.calibrator: Any = None
        self.is_fitted: bool = False

    def fit(self, base_model: Any, X_val: pd.DataFrame, y_val: pd.Series) -> "ModelCalibrator":
        """Fits calibration curve on validation set using prefit model."""
        self.calibrator = CalibratedClassifierCV(
            estimator=base_model,
            method=self.method,
            cv="prefit"
        )
        self.calibrator.fit(X_val.values, y_val.values)
        self.is_fitted = True
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise RuntimeError("Calibrator not fitted yet.")
        return self.calibrator.predict_proba(X.values)[:, 1]

    def predict(self, X: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)

    @classmethod
    def evaluate_calibration(
        cls,
        y_true: np.ndarray,
        raw_prob: np.ndarray,
        cal_prob: np.ndarray,
        model_name: str = "Model",
    ) -> Dict[str, Any]:
        """Compares reliability metrics before and after calibration."""
        brier_raw = float(brier_score_loss(y_true, raw_prob))
        brier_cal = float(brier_score_loss(y_true, cal_prob))
        ece_raw = compute_ece(y_true, raw_prob, n_bins=10)
        ece_cal = compute_ece(y_true, cal_prob, n_bins=10)

        return {
            "model_name": model_name,
            "raw_brier_score": round(brier_raw, 4),
            "calibrated_brier_score": round(brier_cal, 4),
            "brier_improvement": round(brier_raw - brier_cal, 4),
            "raw_ece": round(ece_raw, 4),
            "calibrated_ece": round(ece_cal, 4),
            "ece_improvement": round(ece_raw - ece_cal, 4),
        }
