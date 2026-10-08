# YANTRAASTRA: Phase F Production ML Inference & Explainability Specification
**Document ID:** YA-DOC-RES-009  
**Author:** YANTRAASTRA Research & ML Engineering Team  
**Date:** October 2026  
**Status:** Production-Ready & Grounded in Verified Artifacts  

---

## 1. Executive Summary

Phase F operationalizes the machine learning models and maintenance decision logic developed across Phases C, D, and E into modular, deterministic, and unit-safe production inference services. 

Rather than deploying isolated models, YANTRAASTRA establishes a cohesive inference pipeline:
```
Raw Sensor Telemetry
       |
       v
Schema Validation & Physical Range Guardrails (Rejects invalid/missing values)
       |
       v
Domain Feature Engineering (Physics interactions: ΔT, Power, Overstrain)
       |
       v
Fitted Scaler Preprocessing (Leakage-free training parameters)
       |
       v
Classification Inference (LightGBM Enhanced Physical Features)
       |
       v
Probability Calibration (Platt Sigmoid Scaling: ECE = 0.0052)
       |
       v
Horizon Inference (PRONOSTIA: Hours | CNC: Cycles | AI4I: Window-only)
       |
       v
TreeSHAP Feature Attribution (Cached local model contributions)
       |
       v
Adaptive Maintenance Engine (Latest Safe Start + 5-State Alert Machine)
       |
       v
Unified Operational Decision & Immutable History Logging
```

---

## 2. Selected Production Models & Empirical Justification

### 2.1 Production Failure Classifier: LightGBM Enhanced
* **Model ID:** `ai4i_lgbm_classifier_v1`
* **Artifact:** `ml/models/lightgbm_enhanced_v1.pkl`
* **Calibration Artifact:** `ml/models/calibrator_sigmoid_v1.pkl`
* **Scaler Artifact:** `ml/artifacts/scalers/ai4i_scaler.pkl`
* **Empirical Justification:**
  - In Phase C benchmark, LightGBM with domain physical features achieved the highest Precision-Recall AUC (**$0.8895$**) and ROC-AUC (**$0.9846$**).
  - Platt Sigmoid calibration reduced Expected Calibration Error (ECE) from $0.0155 \to \mathbf{0.0052}$ (a $66.5\%$ improvement) and Brier score from $0.0130 \to \mathbf{0.0090}$.
  - Sub-millisecond inference latency ($0.0078$ ms/sample).

### 2.2 Production Bearing RUL Model: LightGBM Regressor
* **Model ID:** `pronostia_lgbm_rul_v1`
* **Artifact:** `ml/models/pronostia_best_rul_model.pkl`
* **Target & Unit:** Continuous Remaining Useful Life in genuine **HOURS** (`RUL_HOURS`).
* **Empirical Justification:**
  - Evaluated on 50,364 unseen run-to-failure test inspection windows across 8 held-out bearings.
  - Achieved Test MAE of **$1.4770$ hours**, Test RMSE of **$1.8428$ hours**, and cross-bearing MAE of **$1.5839 \pm 0.6594$ hours**.
  - Ultra-fast inference latency ($0.0008$ ms/sample).

### 2.3 Production Tool Wear Horizon Model: XGBoost Regressor
* **Model ID:** `cnc_xgb_cycles_v1`
* **Artifact:** `ml/models/cnc_best_cycle_rul_model.pkl`
* **Target & Unit:** Discrete cutting cycles to failure in **CYCLES** (`RUL_CYCLES`).
* **Empirical Justification:**
  - Evaluated on 167 held-out cutting cycles across independent physical tools.
  - Achieved Test MAE of **$13.02$ cycles** ($R^2 = 0.6944$), with Median Absolute Error of **$9.47$ cycles**.
  - Unit strictly preserved in cycles without unverified physical conversion.

---

## 3. Preprocessing, Feature Engineering & Calibration Architecture

### 3.1 Input Validation Guardrails
Incoming telemetry is validated against operational physical bounds:
- `Type`: Strictly `"L"`, `"M"`, or `"H"`
- `Air temperature [K]`: $[270.0, 350.0]$
- `Process temperature [K]`: $[270.0, 350.0]$
- `Rotational speed [rpm]`: $[500.0, 5000.0]$
- `Torque [Nm]`: $[0.0, 150.0]$
- `Tool wear [min]`: $[0.0, 400.0]$

*Policy:* Missing required fields raise `ValueError`. **Silent imputation or default fabrication of sensor readings is strictly forbidden.**

### 3.2 Preprocessing Path
1. Raw dictionary $\to$ Domain Feature Matrix ($13$ features: $\Delta T_{\text{K}}$, $P_{\text{watts}}$, $\text{Strain}_{\text{tool}\cdot\tau}$, $\frac{P}{\text{rpm}}$, $\frac{T_{\text{proc}}}{T_{\text{air}}}$, type one-hots).
2. Transformed via [`ScalerPreprocessor.load("ml/artifacts/scalers/ai4i_scaler.pkl")`](file:///Users/kruthikhareddy/Desktop/YantraAstra/ml/artifacts/scalers/ai4i_scaler.pkl) fitted strictly on the Phase B training split.
3. Raw probabilities mapped via Platt Sigmoid:
   $$P_{\text{calibrated}}(y=1 | x) = \frac{1}{1 + \exp(A \cdot f(x) + B)}$$
   guaranteeing calibrated risk in $[0.0, 1.0]$.

---

## 4. TreeSHAP Explainability Architecture

* **Service Class:** [`ModelExplainabilityService`](file:///Users/kruthikhareddy/Desktop/YantraAstra/ml/inference/explainability.py#L13) (`ml/inference/explainability.py`)
* **Optimization:** `shap.TreeExplainer` parses tree structures once during service initialization and caches the tree graph, ensuring low-latency online explanations.
* **Attribution Output Schema:**
  - `rank`: Contribution order ($1$ to $k$) based on absolute attribution magnitude.
  - `feature_name`: Exact physical sensor or domain feature.
  - `feature_value`: Standardized value of the feature for the instance.
  - `shap_contribution`: Local log-odds contribution.
  - `direction`: `"INCREASES_FAILURE_RISK"` (positive) vs `"DECREASES_FAILURE_RISK"` (negative).
* **Research Disclaimer:**
  > *"SHAP values reflect model-internal feature contributions towards the predicted score. They do NOT constitute causal physical root cause analysis."*

---

## 5. End-to-End Pipeline Integration (`UnifiedInferencePipeline`)

The unified service [`UnifiedInferencePipeline`](file:///Users/kruthikhareddy/Desktop/YantraAstra/ml/inference/unified_service.py#L20) integrates classification, calibration, horizon prediction, SHAP explanation, and the Phase D/E [`YantraAstraService`](file:///Users/kruthikhareddy/Desktop/YantraAstra/ml/maintenance/service.py#L22).

### Canonical Output Schema (Authentic AI4I Failure Row: Product ID L47230):
```json
{
  "machine_id": null,
  "is_machine_id_provided": false,
  "source_record_id": "L47230",
  "source_id_type": "PRODUCT_ID",
  "failure_probability_raw": 0.9952,
  "failure_probability_calibrated": 0.8689,
  "is_failure_predicted": true,
  "horizon_value": null,
  "horizon_unit": null,
  "horizon_type": "NOT_SUPPORTED",
  "horizon_model": null,
  "maintenance_duration": null,
  "safety_buffer": null,
  "latest_safe_start": null,
  "latest_safe_start_unit": null,
  "safe_window_remaining": null,
  "alert_state": "RED",
  "is_overdue": false,
  "delivery_channels": ["IN_APP", "EMAIL", "SMS"],
  "status_summary": "RED: Critical failure risk detected (86.89%). Immediate maintenance action is recommended. (Continuous RUL horizon unavailable on this asset).",
  "shap_explanation": {
    "base_expected_value": -5.6887,
    "top_contributors": [
      {
        "rank": 1,
        "feature_name": "power_watts",
        "feature_value": -4.5781,
        "shap_contribution": 7.0939,
        "direction": "INCREASES_FAILURE_RISK",
        "interpretation": "Feature contributing rank #1 to the model prediction."
      },
      {
        "rank": 2,
        "feature_name": "Rotational speed [rpm]",
        "feature_value": 7.3340,
        "shap_contribution": 2.2228,
        "direction": "INCREASES_FAILURE_RISK",
        "interpretation": "Feature contributing rank #2 to the model prediction."
      },
      {
        "rank": 3,
        "feature_name": "power_to_speed_ratio",
        "feature_value": -3.5383,
        "shap_contribution": 1.3437,
        "direction": "INCREASES_FAILURE_RISK",
        "interpretation": "Feature contributing rank #3 to the model prediction."
      },
      {
        "rank": 4,
        "feature_name": "Torque [Nm]",
        "feature_value": -3.5383,
        "shap_contribution": 0.6711,
        "direction": "INCREASES_FAILURE_RISK",
        "interpretation": "Feature contributing rank #4 to the model prediction."
      },
      {
        "rank": 5,
        "feature_name": "strain_tool_torque",
        "feature_value": -1.2871,
        "shap_contribution": -0.2058,
        "direction": "DECREASES_FAILURE_RISK",
        "interpretation": "Feature contributing rank #5 to the model prediction."
      }
    ],
    "methodology_disclaimer": "SHAP values reflect model-internal feature contributions towards the predicted score. They do NOT constitute causal physical root cause analysis."
  },
  "prediction_timestamp": 1700000000.0,
  "classifier_metadata": { ... }
}
```

---

## 6. Critical Scientific Limitations & Safeguards

1. **AI4I Classification vs Continuous RUL:**
   The AI4I dataset contains no continuous degradation trajectories. It is strictly limited to failure probability within an inspection window. **Continuous RUL hours and artificial deadlines are strictly NOT supported and returned as null.**
2. **Semantic Separation of Machine ID vs Source Record ID:**
   AI4I `Product ID` (e.g. `L47230`) and `UDI` are dataset record / batch identifiers, not persistent physical machine identities. The pipeline exposes them explicitly as `source_record_id` with `source_id_type = 'PRODUCT_ID'`, leaving `machine_id = null` (`is_machine_id_provided = false`) unless an operational asset identifier is genuinely supplied. Identifiers are never fabricated.
3. **Status Summary Agreement:**
   The operational status summary is strictly derived from the final `alert_state` (e.g. `RED: ...`), preventing contradictory nominal labels during critical alerts.
4. **PRONOSTIA RUL Non-Zero Error & Domain Shift:**
   PRONOSTIA RUL predictions exhibit an average error of $\approx 1.5$ hours. While highly accurate within Condition 1 bearings, transfer to Condition 2 exhibits variance ($\pm 0.66$ hours). Predictions must be treated as probabilistic engineering estimates with uncertainty bounds.
5. **CNC Cycle Non-Equivalence to Time:**
   Cutting cycles cannot be converted to physical hours without machine feed rates and part geometry data. Horizon units must remain strictly in CYCLES.
6. **Non-Causal Nature of SHAP:**
   SHAP values quantify how strongly a feature pushed the decision tree ensemble relative to its base value. They do not prove that repairing or altering that feature will mechanically cure the physical failure mode.

---

## 7. Verification Test Suite Results

The comprehensive test suite encompasses **43 tests** (100% passing):
```
tests/test_data_validation.py ......                                     [ 14%]
tests/test_features.py ...                                               [ 21%]
tests/test_leakage_safe_split.py ..                                      [ 26%]
tests/test_preprocessing.py ..                                           [ 30%]
tests/test_production_inference.py ................                      [ 67%]
tests/test_rul_and_maintenance.py .............                          [ 98%]
tests/test_streaming_buffer.py .                                         [100%]
============================== 43 passed in 3.28s ==============================
```
