"""
YANTRAASTRA Preprocessing Pipeline
Enforces strict train-set fitting and transforms validation/test sets without data leakage.
Saves preprocessor artifacts for production inference.
"""

import os
import pickle
from typing import Optional, List, Dict, Any
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, RobustScaler


class ScalerPreprocessor:
    """Production scaler that fits strictly on train folds and saves artifact parameters."""

    def __init__(self, method: str = "standard"):
        """
        method: 'standard' (StandardScaler: z = (x-mu)/sigma) or
                'robust' (RobustScaler: median and IQR)
        """
        self.method = method
        self.scaler = StandardScaler() if method == "standard" else RobustScaler()
        self.feature_names: List[str] = []
        self.is_fitted: bool = False

    def fit(self, X: pd.DataFrame) -> "ScalerPreprocessor":
        """Fits scaler strictly on training feature matrix."""
        self.feature_names = list(X.columns)
        self.scaler.fit(X.values)
        self.is_fitted = True
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Transforms feature matrix using fitted parameters without re-fitting."""
        if not self.is_fitted:
            raise RuntimeError("Cannot transform before fitting. Call fit() first.")
        # Ensure column alignment
        X_aligned = X[self.feature_names]
        scaled_vals = self.scaler.transform(X_aligned.values)
        return pd.DataFrame(scaled_vals, index=X.index, columns=self.feature_names)

    def fit_transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Fits strictly on provided matrix and transforms it."""
        return self.fit(X).transform(X)

    def save(self, filepath: str) -> None:
        """Persists fitted scaler artifact to disk."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "wb") as f:
            pickle.dump({
                "method": self.method,
                "scaler": self.scaler,
                "feature_names": self.feature_names,
                "is_fitted": self.is_fitted,
            }, f)

    @classmethod
    def load(cls, filepath: str) -> "ScalerPreprocessor":
        """Loads fitted scaler artifact from disk."""
        with open(filepath, "rb") as f:
            data = pickle.load(f)
        obj = cls(method=data["method"])
        obj.scaler = data["scaler"]
        obj.feature_names = data["feature_names"]
        obj.is_fitted = data["is_fitted"]
        return obj
