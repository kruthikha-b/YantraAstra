# YANTRAASTRA: The Research Gap & System Contributions
**Document ID:** YA-DOC-RES-005  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Approved / Conceptual & Scientific Foundation  

---

## 1. The Core Research Gap: Predictive Accuracy vs. Operational Decision

A critical disparity exists between academic predictive maintenance literature and real-world industrial plant operations.

Academic research papers universally optimize for **predictive accuracy, ROC-AUC, or offline RUL metrics**:
- **Paper 1 (Pooja et al., IEEE 2026):** Optimizes XGBoost to classify whether an IoT sensor reading corresponds to a machine failure ($98.2\%$ accuracy, $95.7\%$ F1).
- **Paper 3 (Shen et al., Springer 2026):** Benchmarks hybrid LightGBM-XGBoost with Boruta feature selection to achieve $99.1\%$ tool wear state classification.
- **Paper 11 (Pujatti et al., Springer 2025):** Deploys deep autoencoders and Prophet to estimate RUL on benchmark run-to-failure bearings.

### The Operational Failure of Existing Literature
In an actual manufacturing facility (automotive stamping, CNC machining, aerospace milling), **a failure prediction or an isolated RUL number alone does not solve the maintenance problem**:
1. Knowing a machine has an $82\%$ chance of failure tells the plant manager *nothing* about **when maintenance must begin**.
2. Knowing a bearing has $14$ hours of remaining life is dangerous if a replacement procedure takes $8$ hours to execute and replacement parts require $8$ hours to stage — the plant will suffer catastrophic in-production breakdown before the technician turns a wrench.
3. Static schedules fail because degradation is nonlinear: a machine operating under elevated cutting speeds or thermal strain will see its remaining horizon collapse from $24$ hours down to $8$ hours in real time.

Existing academic literature **terminates at the point of prediction**. None of the surveyed papers operationalize the prediction into an adaptive, closed-loop maintenance execution window.

---

## 2. Comparative Research Gap Matrix

| Architectural Dimension | Paper 1 (Pooja et al., IEEE 2026) | Paper 3 (Shen et al., Springer 2026) | Paper 11 (Pujatti et al., Springer 2025) | YANTRAASTRA Platform |
| :--- | :--- | :--- | :--- | :--- |
| **Model Output** | Static Binary Classification ($0 = \text{Normal}, 1 = \text{Fail}$) | 4-Class Discrete Wear State | Health Index ($HI \in [0, 1]$) & RUL point estimate | Calibrated Risk + Failure Horizon + Maintenance Deadline |
| **Probability Quality** | Raw, uncalibrated classifier score | Uncalibrated softmax probabilities | Deterministic regression output | Calibrated probability via Platt/Isotonic scaling (audited via Brier score) |
| **Time-to-Action Link** | **None.** No time dimension. | **None.** Discrete cycle state only. | Academic RUL curve ($RUL_{pred}$). | **Direct Operational Equation:** $\text{Latest Safe Start} = \text{Horizon} - \text{Duration} - \text{Buffer}$ |
| **Operational Constraints** | Ignored | Ignored | Ignored | Incorporates physical repair time and technician safety buffer |
| **Dynamic Recalculation** | Absent | Offline static batch | Updates RUL via streaming | **Real-Time Adaptive Trigger:** Dynamically revises intervention deadline as telemetry arrives |
| **Alert Escalation** | Static binary threshold | Static class label display | Static warning flags ($HI < 20\%$) | Multi-tier escalation based on shrinking intervention window (GREEN $\to$ OVERDUE) |
| **Closed-Loop Lifecycle** | None (read-only output) | Static dashboard mockup | Edge communication pipeline | End-to-end: predict $\to$ alert $\to$ schedule $\to$ execute $\to$ post-maintenance risk reset |
| **Multi-Tenancy** | Single dataset table | Single tool dataset | Single bearing test rig | Multi-company, multi-plant, multi-machine type enterprise hierarchy |

---

## 3. The YANTRAASTRA Scientific Contribution

YANTRAASTRA does not merely re-run machine learning algorithms on benchmark tables. It bridges the gap between machine condition intelligence and time-critical industrial execution.

### Contribution 1: The Adaptive Maintenance Deadline Engine
YANTRAASTRA formalizes the calculation of the **Latest Safe Maintenance Start ($LSS$)**:

$$\text{Latest Safe Maintenance Start}_i(t) = \text{Failure Horizon}_i(t) - \text{Maintenance Duration}_i - \text{Safety Buffer}_i$$

- **Dynamism:** When new high-frequency sensor readings arrive via REST or bulk telemetry, the failure horizon $\text{Failure Horizon}_i(t)$ is re-inferred. If an unexpected vibration spike occurs, the horizon decreases, and the deadline dynamically shifts forward in time.
- **Auditability:** Every shift in $LSS$ is recorded in `PredictionHistory`, providing researchers and operations managers with the first empirical dataset of **Maintenance Deadline Volatility**.

### Contribution 2: Multi-Modality Horizon Integrity
Rather than pretending all industrial datasets produce continuous hours of life, YANTRAASTRA enforces rigorous modality separation:
- **Continuous Wall-Clock RUL (Hours):** Validated on genuine run-to-failure data (PRONOSTIA).
- **Cycle-Based Tool Progression (Cycles):** Validated on milling cuts (CNC Milling).
- **Discrete Horizon Windows (Operating Hours):** Validated on multivariate sensor tables (AI4I 2020).
Unit consistency is strictly enforced in software, eliminating the fatal flaw of subtracting hours from cycles.

### Contribution 3: Leakage-Safe Experimental Benchmark
YANTRAASTRA corrects the methodological flaws present in Paper 1:
- Eliminates random row splitting that leaks progressive tool wear across folds.
- Implements Group-Aware (tool-aware) and Time-Aware splits.
- Replaces raw accuracy with PR-AUC, Recall, and Brier score evaluation.
- Benchmarks 6 foundational models (KNN, SVM, DT, RF, XGBoost, LightGBM) plus leakage-free Stacking Ensembles.

### Contribution 4: Closed-Loop Post-Maintenance Verification
In prior literature, the problem ends when failure is predicted. In YANTRAASTRA:
- Technicians log the start and completion of physical repairs.
- Once maintenance is completed, the system continues monitoring new sensor data.
- The pipeline recomputes risk on post-maintenance telemetry to verify that the replacement parts restored baseline operating health before clearing alerts.

---

## 4. Scientific Language & Claims Policy

To maintain scientific defensibility in publications, thesis presentations, and technical documentation, the following linguistic rules are strictly enforced:

### Approved Scientific Language
- *"We propose a time-aware adaptive maintenance decision layer..."*
- *"We evaluated six classification architectures and an out-of-fold stacking ensemble on the benchmark dataset..."*
- *"Experimental results demonstrate that probability calibration significantly improves Brier score reliability..."*
- *"On the PRONOSTIA accelerated degradation dataset, the model demonstrated a mean absolute error of..."*
- *"SHAP attribution indicates that spindle current variance and vibration RMS were the strongest contributors to the elevated risk score..."*

### Strictly Prohibited Claims
- **DO NOT CLAIM:** *"YANTRAASTRA is a novel, patentable AI architecture."* (Unsubstantiated prior-art claim).
- **DO NOT CLAIM:** *"YANTRAASTRA guarantees zero unplanned factory downtime."* (Scientifically impossible in stochastic industrial systems).
- **DO NOT CLAIM:** *"YANTRAASTRA predicts the exact physical time of machine breakdown."* (All models produce probabilistic estimates with confidence intervals).
- **DO NOT CLAIM:** *"SHAP identifies the physical metallurgical cause of failure."* (SHAP explains feature contribution within the trained statistical model, not physical mechanical causality).
