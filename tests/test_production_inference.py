"""
YANTRAASTRA Phase F Comprehensive Production Inference & Explainability Test Suite
Tests input schema validation, preprocessing consistency, probability calibration,
horizon unit safety, TreeSHAP explanation outputs, model registry metadata,
deterministic reproducibility, absence of fake RUL hours on AI4I,
non-fabrication of machine IDs, and status summary consistency.
"""

import pytest
import numpy as np
import pandas as pd

from ml.inference.model_registry import default_model_registry, ModelMetadata
from ml.inference.classification_service import ProductionClassifierService
from ml.inference.horizon_service import ProductionHorizonService
from ml.inference.explainability import ModelExplainabilityService
from ml.inference.unified_service import UnifiedInferencePipeline
from ml.maintenance.service import YantraAstraService


@pytest.fixture
def valid_telemetry():
    return {
        "Type": "M",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551.0,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 10.0,
    }


@pytest.fixture
def classifier_service():
    return ProductionClassifierService()


@pytest.fixture
def horizon_service():
    return ProductionHorizonService()


class TestModelRegistry:
    def test_registry_contains_validated_models(self):
        reg = default_model_registry
        models = reg.list_models()
        assert len(models) >= 3

        ids = [m["model_id"] for m in models]
        assert "ai4i_lgbm_classifier_v1" in ids
        assert "pronostia_lgbm_rul_v1" in ids
        assert "cnc_xgb_cycles_v1" in ids

    def test_registry_metadata_integrity(self):
        meta = default_model_registry.get_model_metadata("ai4i_lgbm_classifier_v1")
        assert meta.num_features == 13
        assert meta.target == "Machine failure"
        assert meta.calibration_method == "platt_sigmoid"
        assert "pr_auc" in meta.evaluation_metrics
        assert meta.evaluation_metrics["pr_auc"] == 0.8895


class TestClassificationService:
    def test_valid_classification_prediction(self, classifier_service, valid_telemetry):
        res = classifier_service.predict(valid_telemetry, timestamp=1000.0)
        assert "failure_probability_raw" in res
        assert "failure_probability_calibrated" in res
        assert 0.0 <= res["failure_probability_raw"] <= 1.0
        assert 0.0 <= res["failure_probability_calibrated"] <= 1.0
        assert res["timestamp"] == 1000.0
        assert res["model_id"] == "ai4i_lgbm_classifier_v1"
        assert len(res["engineered_features"]) == 13

    def test_missing_required_input_raises_error(self, classifier_service, valid_telemetry):
        invalid_input = valid_telemetry.copy()
        del invalid_input["Torque [Nm]"]
        with pytest.raises(ValueError, match="Missing required sensor input"):
            classifier_service.predict(invalid_input)

    def test_physically_invalid_sensor_range_raises_error(self, classifier_service, valid_telemetry):
        invalid_input = valid_telemetry.copy()
        invalid_input["Air temperature [K]"] = 550.0  # Physically absurd
        with pytest.raises(ValueError, match="physically invalid"):
            classifier_service.predict(invalid_input)

    def test_invalid_machine_type_raises_error(self, classifier_service, valid_telemetry):
        invalid_input = valid_telemetry.copy()
        invalid_input["Type"] = "Z"  # Not L, M, H
        with pytest.raises(ValueError, match="Invalid categorical value"):
            classifier_service.predict(invalid_input)

    def test_deterministic_classification_inference(self, classifier_service, valid_telemetry):
        res1 = classifier_service.predict(valid_telemetry, timestamp=500.0)
        res2 = classifier_service.predict(valid_telemetry, timestamp=500.0)
        assert res1["failure_probability_raw"] == res2["failure_probability_raw"]
        assert res1["failure_probability_calibrated"] == res2["failure_probability_calibrated"]


class TestHorizonService:
    def test_pronostia_horizon_hours(self, horizon_service):
        dummy_pr = np.zeros((1, 44))
        res = horizon_service.predict_pronostia_rul(dummy_pr, timestamp=100.0)
        assert res["horizon_unit"] == "hours"
        assert res["horizon_type"] == "RUL_HOURS"
        assert res["horizon_value"] >= 0.0
        assert res["timestamp"] == 100.0

    def test_cnc_horizon_cycles(self, horizon_service):
        dummy_cnc = np.zeros((1, 125))
        res = horizon_service.predict_cnc_horizon(dummy_cnc, timestamp=100.0)
        assert res["horizon_unit"] == "cycles"
        assert res["horizon_type"] == "RUL_CYCLES"
        assert res["horizon_value"] >= 0.0
        assert res["timestamp"] == 100.0

    def test_ai4i_continuous_rul_strictly_rejected(self, horizon_service):
        with pytest.raises(ValueError, match="does NOT support genuine continuous RUL"):
            horizon_service.predict_ai4i_horizon()


class TestSHAPExplainability:
    def test_shap_explanation_structure_and_wording(self, classifier_service, valid_telemetry):
        scaled = classifier_service.preprocess_telemetry(valid_telemetry)
        explainer_service = ModelExplainabilityService(
            model=classifier_service.model,
            feature_names=classifier_service.metadata.feature_names,
        )
        res = explainer_service.explain_prediction(scaled, top_k=5)

        assert "top_contributors" in res
        assert len(res["top_contributors"]) == 5
        top1 = res["top_contributors"][0]
        assert top1["rank"] == 1
        assert "feature_name" in top1
        assert "feature_value" in top1
        assert "shap_contribution" in top1
        assert top1["direction"] in {"INCREASES_FAILURE_RISK", "DECREASES_FAILURE_RISK"}
        # Verify research wording: NOT claiming causal root cause
        assert "not constitute causal physical root cause" in res["methodology_disclaimer"].lower()
        assert "Feature contributing rank" in top1["interpretation"]


class TestUnifiedInferencePipeline:
    def test_end_to_end_pipeline_integration_with_explicit_horizon(self, valid_telemetry):
        pipeline = UnifiedInferencePipeline()
        machine_id = "CNC_MILL_LINE1"

        res = pipeline.process_telemetry(
            machine_id=machine_id,
            raw_telemetry=valid_telemetry,
            override_horizon_value=24.0,
            override_horizon_unit="hours",
            timestamp=2000.0,
            explain=True,
        )

        assert res["machine_id"] == machine_id
        assert 0.0 <= res["failure_probability_calibrated"] <= 1.0
        assert res["horizon_value"] == 24.0
        assert res["horizon_unit"] == "hours"
        assert res["latest_safe_start"] == 16.0  # 24 - 6 - 2 = 16
        assert res["latest_safe_start_unit"] == "hours"
        assert res["is_overdue"] is False
        assert res["alert_state"] in {"GREEN", "YELLOW"}
        assert len(res["shap_explanation"]["top_contributors"]) == 5
        assert res["status_summary"].startswith(f"{res['alert_state']}:")

        hist = pipeline.maintenance_service.history_store.get_history(machine_id)
        assert len(hist) == 1
        assert hist[0].latest_safe_start == 16.0

    def test_ai4i_cannot_emit_rul_hours(self, valid_telemetry):
        """
        Regression Test: AI4I telemetry MUST NOT produce continuous RUL hours.
        When genuine continuous RUL is unavailable, horizon and LSS must be None/NOT_SUPPORTED.
        """
        pipeline = UnifiedInferencePipeline()
        res = pipeline.process_telemetry(
            raw_telemetry=valid_telemetry,
            timestamp=3000.0,
        )

        assert res["horizon_value"] is None
        assert res["horizon_unit"] is None
        assert res["horizon_type"] == "NOT_SUPPORTED"
        assert res["horizon_model"] is None
        assert res["latest_safe_start"] is None
        assert res["latest_safe_start_unit"] is None
        assert res["safe_window_remaining"] is None
        assert res["status_summary"].startswith(f"{res['alert_state']}:")

    def test_missing_machine_id_not_fabricated(self, valid_telemetry):
        """
        Regression Test: Telemetry without a machine ID must return None, not a fabricated ID.
        """
        pipeline = UnifiedInferencePipeline()
        res = pipeline.process_telemetry(
            raw_telemetry=valid_telemetry,  # Contains no Product ID, UDI, or machine_id
        )
        assert res["machine_id"] is None
        assert res["is_machine_id_provided"] is False

    def test_authentic_product_id_exposed_as_source_record_id(self, valid_telemetry):
        """
        Regression Test: AI4I Product ID must NOT be represented semantically as machine_id.
        It is exposed as source_record_id with source_id_type='PRODUCT_ID', while machine_id remains None.
        """
        pipeline = UnifiedInferencePipeline()
        telemetry_with_pid = valid_telemetry.copy()
        telemetry_with_pid["Product ID"] = "M14860"

        res = pipeline.process_telemetry(
            raw_telemetry=telemetry_with_pid,
        )
        assert res["machine_id"] is None
        assert res["is_machine_id_provided"] is False
        assert res["source_record_id"] == "M14860"
        assert res["source_id_type"] == "PRODUCT_ID"

    def test_operational_machine_id_distinguished_from_source_record_id(self, valid_telemetry):
        """
        Regression Test: When a persistent physical machine_id is genuinely provided,
        it is preserved as machine_id alongside source_record_id.
        """
        pipeline = UnifiedInferencePipeline()
        telemetry_with_both = valid_telemetry.copy()
        telemetry_with_both["Product ID"] = "M14860"

        res = pipeline.process_telemetry(
            raw_telemetry=telemetry_with_both,
            machine_id="CNC_MILL_PHYSICAL_04",
        )
        assert res["machine_id"] == "CNC_MILL_PHYSICAL_04"
        assert res["is_machine_id_provided"] is True
        assert res["source_record_id"] == "M14860"
        assert res["source_id_type"] == "PRODUCT_ID"

    def test_status_summary_always_agrees_with_alert_state(self, valid_telemetry):
        """
        Regression Test: Status summary must strictly derive from and match alert_state.
        """
        pipeline = UnifiedInferencePipeline()

        # 1. Nominal case
        res_green = pipeline.process_telemetry(
            raw_telemetry=valid_telemetry,
        )
        assert res_green["status_summary"].startswith(f"{res_green['alert_state']}:")
        assert "NOMINAL" not in res_green["status_summary"] or res_green["alert_state"] == "GREEN"

        # 2. Critical failure risk case
        crit_telemetry = valid_telemetry.copy()
        crit_telemetry["Torque [Nm]"] = 120.0
        crit_telemetry["Tool wear [min]"] = 230.0
        res_crit = pipeline.process_telemetry(
            raw_telemetry=crit_telemetry,
        )
        assert res_crit["status_summary"].startswith(f"{res_crit['alert_state']}:")
        if res_crit["alert_state"] == "RED":
            assert not res_crit["status_summary"].startswith("NOMINAL")
            assert res_crit["status_summary"].startswith("RED:")
