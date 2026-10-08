"""
YANTRAASTRA Model Registry & Metadata
Factual metadata registry recording validated production model artifacts, schemas,
evaluation metrics, preprocessing paths, and supported horizon units.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict


@dataclass
class ModelMetadata:
    model_id: str
    model_name: str
    version: str
    dataset: str
    target: str
    target_type: str  # 'CLASSIFICATION', 'RUL_HOURS', 'RUL_CYCLES'
    target_unit: Optional[str]  # None, 'hours', 'cycles'
    feature_names: List[str]
    num_features: int
    preprocessing_artifact: str
    model_artifact: str
    calibration_artifact: Optional[str] = None
    calibration_method: Optional[str] = None
    evaluation_metrics: Dict[str, Any] = field(default_factory=dict)
    notes: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ModelRegistry:
    """
    Lightweight, deterministic in-memory registry of validated production models.
    """

    def __init__(self):
        self._registry: Dict[str, ModelMetadata] = {}
        self._register_default_production_models()

    def _register_default_production_models(self) -> None:
        # 1. AI4I Production Failure Classifier
        self.register(
            ModelMetadata(
                model_id="ai4i_lgbm_classifier_v1",
                model_name="LightGBM_Physical_Enhanced_Classifier",
                version="1.0.0",
                dataset="AI4I_2020",
                target="Machine failure",
                target_type="CLASSIFICATION",
                target_unit=None,
                feature_names=[
                    "Air temperature [K]",
                    "Process temperature [K]",
                    "Rotational speed [rpm]",
                    "Torque [Nm]",
                    "Tool wear [min]",
                    "temp_diff_K",
                    "power_watts",
                    "strain_tool_torque",
                    "power_to_speed_ratio",
                    "temp_ratio",
                    "type_L",
                    "type_M",
                    "type_H",
                ],
                num_features=13,
                preprocessing_artifact="ml/artifacts/scalers/ai4i_scaler.pkl",
                model_artifact="ml/models/lightgbm_enhanced_v1.pkl",
                calibration_artifact="ml/models/calibrator_sigmoid_v1.pkl",
                calibration_method="platt_sigmoid",
                evaluation_metrics={
                    "roc_auc": 0.9846,
                    "pr_auc": 0.8895,
                    "f1_score": 0.7679,
                    "accuracy": 0.9827,
                    "raw_brier_score": 0.0130,
                    "calibrated_brier_score": 0.0090,
                    "raw_ece": 0.0155,
                    "calibrated_ece": 0.0052,
                },
                notes="LightGBM model with domain-engineered physical interactions and Platt sigmoid calibration.",
            )
        )

        # 2. PRONOSTIA Bearing RUL Regressor
        self.register(
            ModelMetadata(
                model_id="pronostia_lgbm_rul_v1",
                model_name="PRONOSTIA_LightGBM_RUL",
                version="1.0.0",
                dataset="PRONOSTIA",
                target="rul_hours",
                target_type="RUL_HOURS",
                target_unit="hours",
                feature_names=[
                    "ch_h_rms", "ch_h_mean", "ch_h_std", "ch_h_kurtosis", "ch_h_skewness",
                    "ch_h_peak", "ch_h_crest_factor", "ch_h_peak_to_peak", "ch_h_shape_factor",
                    "ch_h_spectral_mean", "ch_h_spectral_std", "ch_h_spectral_kurtosis",
                    "ch_h_dominant_freq", "ch_h_total_power", "ch_h_band_1_energy",
                    "ch_h_band_2_energy", "ch_h_band_3_energy", "ch_h_band_4_energy",
                    "ch_h_env_mean", "ch_h_env_std", "ch_h_env_kurtosis", "ch_h_env_rms",
                    "ch_v_rms", "ch_v_mean", "ch_v_std", "ch_v_kurtosis", "ch_v_skewness",
                    "ch_v_peak", "ch_v_crest_factor", "ch_v_peak_to_peak", "ch_v_shape_factor",
                    "ch_v_spectral_mean", "ch_v_spectral_std", "ch_v_spectral_kurtosis",
                    "ch_v_dominant_freq", "ch_v_total_power", "ch_v_band_1_energy",
                    "ch_v_band_2_energy", "ch_v_band_3_energy", "ch_v_band_4_energy",
                    "ch_v_env_mean", "ch_v_env_std", "ch_v_env_kurtosis", "ch_v_env_rms",
                ],
                num_features=44,
                preprocessing_artifact="ml/artifacts/scalers/pronostia_scaler.pkl",
                model_artifact="ml/models/pronostia_best_rul_model.pkl",
                evaluation_metrics={
                    "test_mae_hours": 1.4770,
                    "test_rmse_hours": 1.8428,
                    "test_r2": 0.0755,
                    "median_ae_hours": 1.2640,
                    "cross_bearing_mae_mean": 1.5839,
                    "cross_bearing_mae_std": 0.6594,
                },
                notes="LightGBM regression for continuous bearing Remaining Useful Life in genuine hours.",
            )
        )

        # 3. CNC Milling Tool Degradation Regressor
        self.register(
            ModelMetadata(
                model_id="cnc_xgb_cycles_v1",
                model_name="CNC_XGBoost_Cycles",
                version="1.0.0",
                dataset="CNC_Milling",
                target="CycleToFailure",
                target_type="RUL_CYCLES",
                target_unit="cycles",
                feature_names=[f"feature_{i}" for i in range(125)],  # 125 sensor signals
                num_features=125,
                preprocessing_artifact="ml/artifacts/scalers/cnc_scaler.pkl",
                model_artifact="ml/models/cnc_best_cycle_rul_model.pkl",
                evaluation_metrics={
                    "test_mae_cycles": 13.0234,
                    "test_rmse_cycles": 18.0552,
                    "test_r2": 0.6944,
                    "median_ae_cycles": 9.4696,
                },
                notes="XGBoost regression for discrete cutting cycles to tool wearout (unit strictly cycles).",
            )
        )

    def register(self, metadata: ModelMetadata) -> None:
        self._registry[metadata.model_id] = metadata

    def get_model_metadata(self, model_id: str) -> ModelMetadata:
        if model_id not in self._registry:
            raise KeyError(f"Model ID '{model_id}' not found in registry. Registered: {list(self._registry.keys())}")
        return self._registry[model_id]

    def list_models(self) -> List[Dict[str, Any]]:
        return [m.to_dict() for m in self._registry.values()]


# Default singleton registry instance
default_model_registry = ModelRegistry()
