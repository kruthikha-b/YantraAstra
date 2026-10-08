# YANTRAASTRA: Dataset Strategy & Experimental Mapping
**Document ID:** YA-DOC-RES-003  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Approved / Research Strategy Specification  

---

## 1. Research Strategy Principles

The cardinal rule of the YANTRAASTRA experimental design is:
> **Never force a dataset to perform a task its underlying data generation process cannot support.**

In academic literature, poor predictive maintenance engineering frequently makes three fatal errors:
1. Taking a static classification dataset (e.g., AI4I 2020) and inventing artificial timestamps to output "32.4 hours remaining RUL".
2. Combining unrelated datasets (e.g., merging bearing vibration data with milling machine temperatures) into a monolithic CSV merely to inflate row counts.
3. Converting discrete manufacturing cycles into hours of time without physical machine speed, tool engagement times, or process parameters.

To maintain strict scientific defensibility, YANTRAASTRA implements a **tri-dataset modular strategy** where each capability is matched to its legitimate data source.

---

## 2. The Three Core Capabilities & Dataset Assignments

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                YANTRAASTRA SYSTEM CAPABILITIES                         │
└────────────────────────────────────────────────────────────────────────────────────────┘
            │                                 │                               │
            ▼                                 ▼                               ▼
 ┌──────────────────────┐         ┌──────────────────────┐        ┌──────────────────────┐
 │    CAPABILITY A:     │         │    CAPABILITY B:     │        │    CAPABILITY C:     │
 │  FAILURE PREDICTION  │         │ FAILURE HORIZON/RUL  │        │  CONTINUOUS SENSOR   │
 │   & CLASSIFICATION   │         │     ESTIMATION       │        │      MONITORING      │
 └──────────────────────┘         └──────────────────────┘        └──────────────────────┘
            │                                 │                               │
            ▼                                 ▼                               ▼
 ┌──────────────────────┐         ┌──────────────────────┐        ┌──────────────────────┐
 │  Base Paper Dataset  │         │ 1. PRONOSTIA (Time)  │        │ Industrial 3D Printer│
 │     (AI4I 2020)      │         │ 2. CNC Milling (Cut) │        │ & Simulated Streams  │
 └──────────────────────┘         └──────────────────────┘        └──────────────────────┘
```

### Capability A: Failure Prediction & Mode Classification
- **Assigned Dataset:** AI4I 2020 Predictive Maintenance Dataset (Base Paper Dataset).
- **Justification:**
  - Directly reproduces and benchmarks the Base Paper (Pooja et al., IEEE 2026).
  - Contains multivariate sensor channels (`Air temperature`, `Process temperature`, `Rotational speed`, `Torque`, `Tool wear`) that capture real physical failure modes (`TWF`, `HDF`, `PWF`, `OSF`, `RNF`).
  - Enables direct benchmarking of 6 classifiers (KNN, SVM, DT, RF, XGBoost, LightGBM) and ensemble combinations.
  - Ideal for testing probability calibration (Platt vs. Isotonic) on extreme class imbalance (3.39% failures).
- **Prohibited Use:** Must **NEVER** be used to predict continuous wall-clock Remaining Useful Life (RUL) in hours.

### Capability B: Failure Horizon & Remaining Useful Life (RUL)
YANTRAASTRA bifurcates Failure Horizon estimation into two physically verified modalities:

#### Modality B1: Continuous Clock-Time RUL (Hours / Minutes)
- **Assigned Dataset:** PRONOSTIA (FEMTO-ST Bearing Degradation Dataset; Paper 11).
- **Justification:**
  - Genuine, un-manipulated run-to-failure vibration data sampled continuously until total mechanical breakdown ($>20g$).
  - Supports continuous regression models (Random Forest Regressor, XGBoost Regressor, LightGBM Regressor) and Health Index curve degradation forecasting.
  - Evaluation metrics: Mean Absolute Error ($MAE$), Root Mean Squared Error ($RMSE$), and Coefficient of Determination ($R^2$).
  - Enables true wall-clock deadline calculation:
    $$\text{Latest Safe Start (hours)} = \text{RUL (hours)} - \text{Maintenance Duration (hours)} - \text{Safety Buffer (hours)}$$

#### Modality B2: Cycle-Based Tool Degradation Horizon (Machining Cycles / Cuts)
- **Assigned Dataset:** CNC Milling Dataset (`FeatureAndMetadata_Milling.csv`; Paper 3).
- **Justification:**
  - Measures physical carbide tool wear progression across 968 discrete milling cuts and 14 tools.
  - Ground-truth target is `CycleToFailure` (remaining cuts until flank wear $VB > 0.4\text{ mm}$).
  - Strictly prevents unit contamination:
    $$\text{Latest Safe Start (cycles)} = \text{CycleToFailure (cycles)} - \text{Tool Change Duration (cycles)} - \text{Safety Buffer (cycles)}$$
  - UI strictly labels units as `CYCLES`, never converting them into hours without cutting speed metadata.

### Capability C: Continuous Multivariate Sensor Monitoring & Ingestion
- **Assigned Dataset:** Industrial 3D Printer Multivariate Telemetry & Simulated Telemetry Streams.
- **Justification:**
  - Validates the real-time REST API ingestion endpoint (`POST /api/sensor-data`).
  - Tests sliding window feature extractors (rolling mean, rolling standard deviation, rate of change) on high-frequency arriving telemetry.
  - Validates the dynamic deadline recalculation engine: as streaming vibration or temperature fluctuates, predicted risk shifts and the system automatically recalculates the intervention deadline without UI reloads.

---

## 3. Experimental Mapping & Deliverables Matrix

| Experiment ID | Experiment Name | Primary Dataset | Secondary / Validation | Target Output | Key Evaluation Metrics |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EXP-01** | Base Paper Reproduction & 6-Model Benchmark | AI4I 2020 | CNC Milling (Binary wear) | Binary Failure Probability $p \in [0, 1]$ | Accuracy, Recall, Precision, F1, ROC-AUC, PR-AUC |
| **EXP-02** | Ensemble & Stacking Evaluation | AI4I 2020 | CNC Milling | Fused Probability $p_{ens} \in [0, 1]$ | PR-AUC, F1-Score, Brier Score, Inference Latency |
| **EXP-03** | Probability Calibration Audit | AI4I 2020 | CNC Milling | Calibrated Probability $p_{cal}$ | Brier Score, Expected Calibration Error (ECE), Reliability Curves |
| **EXP-04** | Continuous RUL Regression | PRONOSTIA | — | Remaining Hours to Failure ($RUL_{hr}$) | MAE, RMSE, $R^2$, Prognostic Horizon Accuracy |
| **EXP-05** | Cycle-Based Degradation Regression | CNC Milling | — | Remaining Cycles ($RUL_{cyc}$) | MAE, RMSE, LOTO Cross-Validation Score |
| **EXP-06** | Explainable AI Attribution | AI4I 2020 | CNC Milling | SHAP Value Waterfalls per Feature | Mean \|SHAP\|, Consistency with Known Physics |
| **EXP-07** | Time-Aware Adaptive Trigger Simulation | PRONOSTIA & CNC | Streaming Telemetry | Dynamic Deadline Trajectory | Warning Lead Time, Late Maintenance Rate, False Alarms |

---

## 4. Multi-Tenant Machine Data Strategy

In real industrial manufacturing, an enterprise plant manages dozens of heterogeneous machines across diverse lines. YANTRAASTRA ingests data according to the following strict hierarchy:

```
Company (e.g., "ABC Manufacturing Corp")
   └── Plant (e.g., "Plant 01 - Pune Spindle Division")
         └── Machine Type (e.g., "CNC Milling", "Hydraulic Press", "Lathe")
               └── Machine (e.g., "CNC-001", "CNC-002", "PRESS-004")
                     ├── Historical Baseline Sensor Readings
                     ├── Dynamic Ingested Telemetry Stream
                     ├── Model Pipeline Association
                     └── Configured (Maintenance Duration, Safety Buffer)
```

### Ingestion Identity Preservation Rules
1. **Source IDs Preserved:** If the uploaded dataset contains an authentic machine or tool identifier (e.g., `Tool Number` in CNC Milling), it is stored as `source_machine_id` without modification.
2. **No Fabricated Machine IDs:** If the uploaded dataset lacks machine identifiers (e.g., AI4I 2020), YANTRAASTRA generates a distinct, namespaced internal UUID (`internal_entity_id`) and explicitly flags the record metadata:
   ```json
   {
     "source_id": null,
     "internal_id": "mach-ai4i-batch-001",
     "id_provenance": "SYSTEM_GENERATED_BATCH_FALLBACK"
   }
   ```
   The UI will display `Batch Instance (Internal ID)` rather than pretending the raw file contained individual factory machine serial numbers.
3. **Bulk File Separation:** In bulk CSV uploads, machine boundaries may be designated either by a dedicated CSV column (e.g., `machine_id`), or by multi-file ZIP ingestion where each CSV file corresponds to an individual physical asset.
