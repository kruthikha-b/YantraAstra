# YANTRAASTRA: Phase B Ingestion, Preprocessing & Leakage Audit
**Document ID:** YA-DOC-RES-006  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Executed & Verified via Automated Test Harness  

---

## 1. Executive Summary

Phase B implements the end-to-end data ingestion, validation, feature engineering, and leakage-safe dataset splitting pipeline for YANTRAASTRA. 

Every dataset used is an **authentic, un-manipulated scientific dataset** downloaded directly from primary academic repositories:
1. **AI4I 2020 Predictive Maintenance Dataset:** Ingested from UCI Machine Learning Repository.
2. **CNC Milling Tool Condition Dataset (`FeatureAndMetadata_Milling.csv`):** Ingested from Nature Scientific Data / Figshare (Piecuch & Żabiński 2025; analyzed by Shen et al. 2026).
3. **PRONOSTIA (FEMTO-ST Bearing Degradation Dataset):** Ingested from IEEE PHM 2012 benchmark repository (analyzed by Pujatti et al. 2025).
4. **Streaming Ingestion Interface:** Implemented as a high-frequency FIFO sliding window buffer with rolling statistical feature extractors (`MachineStreamBuffer`), without fabricating synthetic telemetry.

---

## 2. Ingestion & Validation Summary

| Dataset | Raw Source & File Path | Records / Rows | Attributes | Missing Cells | Duplicates | Physical Range Check |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **AI4I 2020** | UCI ML Repository (`ml/data/raw/ai4i/ai4i2020.csv`) | 10,000 | 14 | 0 (0.0%) | 0 | PASSED (Kelvin $\in [295, 314]$, RPM $\in [1168, 2886]$, Torque $\in [3.8, 76.6]$) |
| **CNC Milling** | Nature Sci. Data / Figshare (`ml/data/raw/cnc_milling/FeatureAndMetadata_Milling.csv`) | 968 cuts | 131 | 0 (0.0%) | 0 | PASSED (14 tools, $VB$-derived $CycleToFailureNormalized \in [0, 1]$) |
| **PRONOSTIA** | FEMTO-ST / IEEE PHM 2012 (`ml/data/raw/pronostia/femto_rul_features_all_bearings.parquet`) | 99,556 snapshots | 49 | 0 (0.0%) | 0 | PASSED (17 bearings, continuous RUL $\in [0.0, 7.78]$ hours) |

---

## 3. Feature Engineering & Physical Formulation

### 3.1 AI4I 2020 Tabular Feature Engineering (`AI4IFeatureEngineer`)
Preserves the 5 raw sensor columns and derives physical interaction terms directly reflecting known failure equations:
- **Temperature Difference:** $\Delta T = T_{\text{process}} - T_{\text{air}}$ (Kelvin) — Driver of Heat Dissipation Failure (HDF).
- **Mechanical Power:** $P_{\text{watts}} = \tau \times \left(\frac{2\pi \times \text{rpm}}{60}\right)$ (Watts) — Driver of Power Failure (PWF).
- **Tool-Torque Overstrain:** $\text{Strain} = \text{Tool wear [min]} \times \text{Torque [Nm]}$ — Driver of Overstrain Failure (OSF).
- **Power-to-Speed Ratio:** $\frac{P}{\text{rpm}}$
- **Thermal Expansion Ratio:** $\frac{T_{\text{process}}}{T_{\text{air}}}$
- **Product Type One-Hot Encoding:** `type_L`, `type_M`, `type_H`
- *Exclusions:* Identifiers (`UDI`, `Product ID`) and target columns (`Machine failure`, `TWF`, `HDF`, `PWF`, `OSF`, `RNF`) are strictly excluded from feature matrix $X$.
- *Total Output Predictors:* 13 features.

### 3.2 CNC Milling Progression-Proxy Removal (`CNCMillingFeatureEngineer`)
Following Shen et al. (Paper 3 Table 9), features that directly encode tool progression or countdown are strictly dropped to prevent artificial leakage:
- **Dropped Progression Columns:** `FileName`, `SampleIndex`, `NumberOfCycle` ($r=0.776$), `CycleToFailure` ($r=0.812$), `CycleToFailureNormalized` ($r=1.0$), `TollIndex` (used as group array, not feature).
- **Retained Features:** 120 statistical vibration (spindle + work table) and motor current channels + 5 cutting process parameters (`ADOC`, `RDOC`, `HardnessMean`, `ToolHolderLength`, `MillingToolType`).
- **Target Construction:**
  - Multi-class Tool Wear Target:
    - 0: Healthy ($CycleToFailureNormalized \ge 0.75$) [244 samples]
    - 1: Slight Wear ($0.50 \le CycleToFailureNormalized < 0.75$) [241 samples]
    - 2: Moderate Wear ($0.25 \le CycleToFailureNormalized < 0.50$) [239 samples]
    - 3: Severe Wear ($CycleToFailureNormalized < 0.25$, end of tool life) [244 samples]
  - Tool Life Regression Target: `CycleToFailure` strictly in **CYCLES / CUTS**. Never converted to hours without physical feed-rate metadata.
- *Total Output Predictors:* 125 features.

### 3.3 PRONOSTIA Run-to-Failure Vibration Features (`PronostiaFeatureEngineer`)
- **Retained Features:** 44 DSP time-domain and envelope vibration features across horizontal and vertical channels (RMS, mean, std, kurtosis, skewness, peak, crest factor, shape factor, peak-to-peak, spectral mean, envelope kurtosis, envelope RMS).
- **Target Extraction:**
  - Continuous Remaining Useful Life in Hours: $RUL_{\text{hours}} = \text{rul\_seconds} / 3600.0$ ($0.00$ to $7.78$ hours).
  - Normalized Health Index: $HI = \text{rul\_norm} \in [0.0, 1.0]$.
  - Group Array: `bearing_id` (17 distinct physical bearings).
- *Total Output Predictors:* 44 features.

---

## 4. Leakage-Safe Splitting & Partition Verification

Every split was subjected to an automated leakage audit verifying **ZERO index overlap** and **ZERO entity overlap**:

| Dataset | Split Type | Train Set | Validation Set | Test Set | Leakage Audit Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AI4I 2020** | Stratified 3-way Split ($70/15/15$) | 7,000 samples (237 failures, $3.39\%$) | 1,500 samples (51 failures, $3.40\%$) | 1,500 samples (51 failures, $3.40\%$) | `is_leak_free: True`, Index overlap = 0 |
| **CNC Milling** | Group-Aware Split across 14 tools | 10 Tools (568 cuts) Tools: `[2, 3, 4, 6, 7, 10, 11, 102, 103, 105]` | 2 Tools (233 cuts) Tools: `[9, 101]` | 2 Tools (167 cuts) Tools: `[5, 8]` | `is_leak_free: True`, Index overlap = 0, Tool overlap = 0 |
| **PRONOSTIA** | Run-to-Failure Bearing Split | 6 Bearings (30,136 rows) `Bearing1_1, 1_2, 2_1, 2_2, 3_1, 3_2` | 3 Bearings (19,056 rows) `Bearing1_3, 2_3, 3_3` | 8 Bearings (50,364 rows) `Bearing1_4–1_7, 2_4–2_7` | `is_leak_free: True`, Index overlap = 0, Bearing overlap = 0 |

---

## 5. Preprocessing & Artifact Storage

Preprocessors adhere to strict fit-transform separation: scalers are fitted **exclusively on the training fold** and saved as reusable serialization artifacts to prevent data snooping:
- `ml/artifacts/scalers/ai4i_scaler.pkl` (StandardScaler fitted on AI4I train set)
- `ml/artifacts/scalers/cnc_scaler.pkl` (RobustScaler fitted on CNC train tools)
- `ml/artifacts/scalers/pronostia_scaler.pkl` (RobustScaler fitted on PRONOSTIA train bearings)

### Processed Parquet Storage:
- `ml/data/processed/ai4i/`: `X_train.parquet`, `X_val.parquet`, `X_test.parquet`, `y_train.parquet`, `y_val.parquet`, `y_test.parquet`, `modes_train.parquet`, `modes_val.parquet`, `modes_test.parquet`
- `ml/data/processed/cnc_milling/`: `X_train.parquet`, `X_val.parquet`, `X_test.parquet`, `y_class_train.parquet`, `y_class_val.parquet`, `y_class_test.parquet`, `y_cycle_train.parquet`, `y_cycle_val.parquet`, `y_cycle_test.parquet`
- `ml/data/processed/pronostia/`: `X_train.parquet`, `X_val.parquet`, `X_test.parquet`, `y_rul_hours_train.parquet`, `y_rul_hours_val.parquet`, `y_rul_hours_test.parquet`, `y_rul_norm_train.parquet`, `y_rul_norm_val.parquet`, `y_rul_norm_test.parquet`

---

## 6. Test Suite Execution
Automated tests executed via pytest:
```bash
python3 -m pytest tests/ -v
```
**Results:** 14 passed in 1.07s
- `test_data_validation.py` (6 tests: schema validation, missing checks, duplicate checks, range constraints) — PASSED
- `test_features.py` (3 tests: AI4I domain physics, CNC progression proxy removal, PRONOSTIA RUL extraction) — PASSED
- `test_leakage_safe_split.py` (2 tests: stratified class preservation, group tool isolation) — PASSED
- `test_preprocessing.py` (2 tests: scaler isolation and artifact persistence) — PASSED
- `test_streaming_buffer.py` (1 test: sliding window rolling statistics and rate of change) — PASSED
