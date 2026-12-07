"""
YANTRAASTRA Unified Production Inference Pipeline
End-to-end orchestration connecting:
Telemetry Validation -> Feature Engineering -> Scaler Preprocessing ->
Calibrated Failure Prediction -> Horizon Estimation -> SHAP Attribution ->
Adaptive Maintenance Engine (LSS + Alert State + Work Order Lifecycle).

Strict scientific protections:
- Never fabricates continuous RUL hours for AI4I tabular data.
- Never fabricates machine identifiers if absent from source telemetry.
- Guarantees status_summary strictly derives from and agrees with alert_state.
"""

from typing import Dict, Any, Optional, Union, List
import time
import numpy as np
import pandas as pd

from ml.inference.classification_service import ProductionClassifierService
from ml.inference.horizon_service import ProductionHorizonService
from ml.inference.explainability import ModelExplainabilityService
from ml.inference.model_registry import default_model_registry
from ml.maintenance.service import YantraAstraService


class UnifiedInferencePipeline:
    """
    Production-ready pipeline executing the end-to-end YANTRAASTRA inference lifecycle.
    """

    def __init__(
        self,
        classifier_service: Optional[ProductionClassifierService] = None,
        horizon_service: Optional[ProductionHorizonService] = None,
        explainability_service: Optional[ModelExplainabilityService] = None,
        maintenance_service: Optional[YantraAstraService] = None,
    ):
        self.classifier_service = classifier_service or ProductionClassifierService()
        self.horizon_service = horizon_service or ProductionHorizonService()

        # Wire explainability to the classifier model
        feat_names = self.classifier_service.metadata.feature_names
        self.explainability_service = explainability_service or ModelExplainabilityService(
            model=self.classifier_service.model,
            feature_names=feat_names,
        )

        self.maintenance_service = maintenance_service or YantraAstraService()
        self.registry = default_model_registry

    def process_telemetry(
        self,
        raw_telemetry: Dict[str, Any],
        machine_id: Optional[str] = None,
        horizon_features: Optional[Union[pd.DataFrame, np.ndarray, Dict[str, Any]]] = None,
        horizon_dataset: Optional[str] = None,
        override_horizon_value: Optional[float] = None,
        override_horizon_unit: Optional[str] = None,
        machine_type: Optional[str] = None,
        timestamp: Optional[float] = None,
        explain: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes end-to-end YANTRAASTRA production workflow:
        1. Resolves machine identifier strictly from source data or argument (never fabricated).
        2. Validates and scales raw sensor telemetry.
        3. Predicts raw and calibrated failure probability.
        4. Predicts Remaining Useful Life / degradation horizon only if genuine stream exists.
           (AI4I strictly returns None / NOT_SUPPORTED for continuous RUL hours).
        5. Calculates local TreeSHAP feature attributions.
        6. Computes Latest Safe Start (if horizon exists) and alert escalation via YantraAstraService.
        """
        ts = timestamp if timestamp is not None else time.time()

        # 1. Distinguish persistent physical asset identifier from source record identifiers
        # machine_id: persistent physical asset identifier, when genuinely provided
        # source_record_id: source/dataset identifier (e.g., AI4I Product ID or UDI)
        # source_id_type: identifier classification
        resolved_machine_id = machine_id or raw_telemetry.get("machine_id")

        if "Product ID" in raw_telemetry:
            source_record_id = str(raw_telemetry["Product ID"])
            source_id_type = "PRODUCT_ID"
        elif "UDI" in raw_telemetry:
            source_record_id = str(raw_telemetry["UDI"])
            source_id_type = "UDI"
        elif "record_id" in raw_telemetry:
            source_record_id = str(raw_telemetry["record_id"])
            source_id_type = "RECORD_ID"
        else:
            source_record_id = None
            source_id_type = None

        # 2. Classification inference (validation + feature engineering + calibration)
        # 2. Domain-specific inference.
        # AI4I uses the failure classifier. CNC and PRONOSTIA use their
        # dedicated RUL models and must never pass through the AI4I classifier.
        dataset = (horizon_dataset or "").strip().upper()

        raw_prob = None
        cal_prob = None
        engineered_feats = None
        clf_result = None

        if dataset in {"AI4I", ""}:
            clf_result = self.classifier_service.predict(
                raw_telemetry,
                timestamp=ts,
            )
            raw_prob = clf_result["failure_probability_raw"]
            cal_prob = clf_result["failure_probability_calibrated"]
            engineered_feats = clf_result["engineered_features"]

        # 3. Horizon inference (strictly preventing fake RUL hours on tabular AI4I)
        # 3. Domain-specific horizon inference
        if override_horizon_value is not None:
            if not override_horizon_unit:
                raise ValueError(
                    "Must provide override_horizon_unit when providing override_horizon_value."
                )

            h_val = float(override_horizon_value)
            h_unit = override_horizon_unit.lower()

            if h_unit not in {"hours", "cycles"}:
                raise ValueError("override_horizon_unit must be 'hours' or 'cycles'.")

            h_type = "RUL_HOURS" if h_unit == "hours" else "RUL_CYCLES"
            h_model = "Configured_Horizon"
            h_model_version = "configured"

        elif horizon_features is not None and horizon_dataset is not None:
            h_info = self.horizon_service.predict_horizon(
                dataset=horizon_dataset,
                features=horizon_features,
                timestamp=ts,
            )

            h_val = h_info["horizon_value"]
            h_unit = h_info["horizon_unit"]
            h_type = h_info["horizon_type"]
            h_model = h_info["model_name"]
            h_model_version = h_info["model_version"]


        else:
            h_val = None
            h_unit = None
            h_type = "NOT_SUPPORTED"
            h_model = None
            h_model_version = None

        # 4. SHAP Explainability
        if explain and clf_result is not None:
            df_scaled = pd.DataFrame([engineered_feats])
            shap_result = self.explainability_service.explain_prediction(
                df_scaled,
                top_k=5
            )
        else:
            shap_result = {}

        # 5. Adaptive Maintenance Service (LSS + Alert State + Escalation + History)
        if clf_result is not None:
            maintenance_model_version = (
                f"{self.classifier_service.metadata.model_name}:"
                f"{self.classifier_service.metadata.version}"
            )
        elif h_model is not None:
            maintenance_model_version = (
                f"{h_model}:{h_model_version}"
                if h_model_version
                else h_model
            )
        else:
            maintenance_model_version = None
        maint_result = self.maintenance_service.process_telemetry(
            machine_id=resolved_machine_id,
            horizon_value=h_val,
            horizon_unit=h_unit,
            horizon_type=h_type,
            failure_probability=raw_prob,
            calibrated_probability=cal_prob,
            model_version=maintenance_model_version,
            machine_type=machine_type,
            timestamp=ts,
            metadata={"raw_telemetry": raw_telemetry, "horizon_model": h_model},
        )

        # 6. Assemble unified response
        return {
            "machine_id": resolved_machine_id,
            "is_machine_id_provided": bool(resolved_machine_id is not None),
            "source_record_id": source_record_id,
            "source_id_type": source_id_type,
            # Probabilities
            "failure_probability_raw": raw_prob,
            "failure_probability_calibrated": cal_prob,
            "is_failure_predicted": (
                clf_result["is_failure_predicted"]
                if clf_result is not None
                else None
            ),
            # Horizon (strictly None / NOT_SUPPORTED when continuous horizon is absent)
            "horizon_value": h_val,
            "horizon_unit": h_unit,
            "horizon_type": h_type,
            "horizon_model": h_model,
            # Maintenance Decision Engine outputs
            "maintenance_duration": maint_result["maintenance_duration"],
            "safety_buffer": maint_result["safety_buffer"],
            "latest_safe_start": maint_result["latest_safe_start"],
            "latest_safe_start_unit": maint_result["latest_safe_start_unit"],
            "safe_window_remaining": maint_result["safe_window_remaining"],
            "alert_state": maint_result["alert_state"],
            "is_overdue": maint_result["is_overdue"],
            "delivery_channels": maint_result["delivery_channels"],
            "status_summary": maint_result["status_summary"],
            # Explainability
            "shap_explanation": shap_result,
            # Metadata
            "prediction_timestamp": ts,
            "classifier_metadata": (
                self.classifier_service.metadata.to_dict()
                if clf_result is not None
                else None
            ),
        }
