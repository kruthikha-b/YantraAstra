"""
YANTRAASTRA Production Horizon Inference Service
Provides unit-safe horizon prediction across PRONOSTIA (hours) and CNC Milling (cycles).
Strictly prevents fabrication of continuous RUL hours on AI4I and forbids invalid unit conversions.
"""

from typing import Dict, Any, Optional, Union
import os
import time
import numpy as np
import pandas as pd

from ml.rul.rul_regressors import RULPredictor
from ml.inference.model_registry import default_model_registry, ModelMetadata


class ProductionHorizonService:
    """
    Production service for evaluating Remaining Useful Life and degradation horizons.
    Enforces unit isolation: PRONOSTIA (hours), CNC (cycles), and disallows artificial AI4I hours.
    """

    def __init__(
        self,
        pronostia_model_path: Optional[str] = None,
        cnc_model_path: Optional[str] = None,
    ):
        self.registry = default_model_registry

        p_meta = self.registry.get_model_metadata("pronostia_lgbm_rul_v1")
        c_meta = self.registry.get_model_metadata("cnc_xgb_cycles_v1")

        p_path = pronostia_model_path or p_meta.model_artifact
        c_path = cnc_model_path or c_meta.model_artifact

        if not os.path.exists(p_path):
            raise FileNotFoundError(f"PRONOSTIA RUL model not found at {p_path}")
        if not os.path.exists(c_path):
            raise FileNotFoundError(f"CNC Cycle RUL model not found at {c_path}")

        self.pronostia_predictor: RULPredictor = RULPredictor.load(p_path)
        self.cnc_predictor: RULPredictor = RULPredictor.load(c_path)

    def predict_pronostia_rul(
        self,
        features: Union[pd.DataFrame, np.ndarray, Dict[str, Any]],
        timestamp: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Predicts continuous bearing Remaining Useful Life in genuine HOURS.
        """
        ts = timestamp if timestamp is not None else time.time()
        if isinstance(features, dict):
            features = pd.DataFrame([features])

        preds = self.pronostia_predictor.predict(features, clip_min=0.0)
        horizon_val = float(preds[0])

        return {
            "horizon_value": round(horizon_val, 4),
            "horizon_unit": "hours",
            "horizon_type": "RUL_HOURS",
            "model_name": self.pronostia_predictor.model_name,
            "model_version": self.pronostia_predictor.version,
            "timestamp": ts,
        }

    def predict_cnc_horizon(
        self,
        features: Union[pd.DataFrame, np.ndarray, Dict[str, Any]],
        timestamp: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Predicts discrete cutting cycles remaining until tool failure in CYCLES/CUTS.
        Does NOT convert cycles to hours.
        """
        ts = timestamp if timestamp is not None else time.time()
        if isinstance(features, dict):
            features = pd.DataFrame([features])

        preds = self.cnc_predictor.predict(features, clip_min=0.0)
        horizon_val = float(preds[0])

        return {
            "horizon_value": round(horizon_val, 4),
            "horizon_unit": "cycles",
            "horizon_type": "RUL_CYCLES",
            "model_name": self.cnc_predictor.model_name,
            "model_version": self.cnc_predictor.version,
            "timestamp": ts,
        }

    def predict_ai4i_horizon(self, *args, **kwargs):
        """
        Strictly forbids fabricating continuous RUL in hours for AI4I.
        """
        raise ValueError(
            "AI4I 2020 dataset does NOT support genuine continuous RUL in hours. "
            "Use classification failure-window risk rather than fabricating remaining operating hours."
        )

    def predict_horizon(
        self,
        dataset: str,
        features: Union[pd.DataFrame, np.ndarray, Dict[str, Any]],
        timestamp: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Routes to the appropriate unit-safe horizon model based on dataset identifier.
        """
        ds_normalized = dataset.lower().replace("-", "_").replace(" ", "_")
        if "pronostia" in ds_normalized or "bearing" in ds_normalized:
            return self.predict_pronostia_rul(features, timestamp=timestamp)
        elif "cnc" in ds_normalized or "milling" in ds_normalized or "cutter" in ds_normalized:
            return self.predict_cnc_horizon(features, timestamp=timestamp)
        elif "ai4i" in ds_normalized:
            return self.predict_ai4i_horizon()
        else:
            raise ValueError(
                f"Unsupported horizon dataset '{dataset}'. Supported: 'PRONOSTIA' (hours), 'CNC_Milling' (cycles)."
            )
