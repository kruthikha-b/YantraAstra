# YANTRAASTRA: Modeling Decisions & Algorithmic Blueprint
**Document ID:** YA-DOC-RES-004  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Approved / Algorithmic Architecture Specification  

---

## 1. Classification Model Benchmark (Capability A)

To establish an uncompromised predictive baseline, YANTRAASTRA benchmarks **six distinct classification algorithms** across identical, leakage-safe data partitions:

```
                          ┌──────────────────────────┐
                          │   Preprocessed Sensor    │
                          │   Features & Snapshots   │
                          └─────────────┬────────────┘
                                        │
           ┌──────────────┬─────────────┼─────────────┬──────────────┬──────────────┐
           ▼              ▼             ▼             ▼              ▼              ▼
     ┌───────────┐  ┌───────────┐ ┌───────────┐ ┌───────────┐  ┌───────────┐  ┌───────────┐
     │    KNN    │  │    SVM    │ │ Decision  │ │  Random   │  │  XGBoost  │  │ LightGBM  │
     │           │  │  (RBF)    │ │   Tree    │ │  Forest   │  │           │  │           │
     └─────┬─────┘  └─────┬─────┘ └─────┬─────┘ └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
           └──────────────┴─────────────┼─────────────┴──────────────┴──────────────┘
                                        │
                                        ▼
                          ┌──────────────────────────┐
                          │ Cross-Validation & Metric│
                          │ Evaluation (PR-AUC, F1)  │
                          └──────────────────────────┘
```

### 1.1 Candidate Model Specifications
1. **K-Nearest Neighbors (KNN):**
   - *Role:* Non-parametric distance baseline.
   - *Preprocessing Requirement:* Strict Standard Scaling ($z = \frac{x - \mu}{\sigma}$) to prevent high-magnitude features (rotational speed) from dominating low-magnitude features (temperature).
   - *Key Hyperparameters:* $k \in \{3, 5, 7, 11\}$, metric = Euclidean / Manhattan.
2. **Support Vector Machine (SVM):**
   - *Role:* Margin-maximizing nonlinear decision boundary using Radial Basis Function (RBF) kernel.
   - *Handling Imbalance:* `class_weight='balanced'` to penalize minority failure misclassifications.
   - *Key Hyperparameters:* $C \in [0.1, 10]$, $\gamma \in [\text{'scale'}, \text{'auto'}, 0.01]$.
3. **Decision Tree (CART):**
   - *Role:* White-box interpretable baseline.
   - *Key Hyperparameters:* `max_depth` $\in [3, 8]$, `min_samples_split` $\ge 10$, `class_weight='balanced'`.
4. **Random Forest (RF):**
   - *Role:* Bagged ensemble of decorrelated trees, strong resistance to overfitting and high variance.
   - *Key Hyperparameters:* `n_estimators` $= 200$, `max_depth` $\in [6, 12]$, `max_features='sqrt'`.
5. **Extreme Gradient Boosting (XGBoost):**
   - *Role:* Exact reproduction model of Base Paper (Pooja et al., IEEE 2026).
   - *Handling Imbalance:* `scale_pos_weight = N_negative / N_positive` ($\approx 9661 / 339 \approx 28.5$).
   - *Key Hyperparameters:* `learning_rate` $\in [0.03, 0.1]$, `max_depth` $\in [3, 6]$, `n_estimators` $\in [100, 300]$, `subsample` $= 0.8$.
6. **Light Gradient Boosting Machine (LightGBM):**
   - *Role:* Fast, leaf-wise gradient boosting as demonstrated in Shen et al. (Paper 3).
   - *Key Hyperparameters:* `num_leaves` $\in [15, 31]$, `learning_rate` $\in [0.03, 0.1]$, `is_unbalance=True`.

### 1.2 Evaluation Metrics & Selection Philosophy
In predictive maintenance, **Accuracy is a deceptively dangerous metric**. In a dataset with 96.6% normal operations, a naive classifier that predicts "healthy" 100% of the time achieves 96.6% accuracy but permits 100% of catastrophic machine failures.

YANTRAASTRA prioritizes:
- **Primary Metric:** **PR-AUC (Precision-Recall Area Under Curve)** — reflects discriminatory power on rare failure classes without optimism bias.
- **Secondary Metric:** **Recall for Failures (True Positive Rate)** — minimizes catastrophic False Negatives.
- **Operational Metric:** **Precision at Operational Threshold** — prevents false alarms that cause unnecessary factory downtime.
- **Calibration Metric:** **Brier Score** — measures probabilistic reliability.

---

## 2. Ensemble Architecture & Leakage-Free Stacking (Capability A)

```
                            Level-0 Base Classifiers
                    ┌──────────────────────────────────────┐
                    │  XGBoost     LightGBM    Random Forest│
                    └──────────────────┬───────────────────┘
                                       │ Out-of-Fold (OOF)
                                       │ Probability Predictions
                                       ▼
                    ┌──────────────────────────────────────┐
                    │      Meta-Learner Level-1            │
                    │   (Logistic Regression / Blender)    │
                    └──────────────────┬───────────────────┘
                                       │ Fused Calibrated
                                       ▼ Prediction
```

### 2.1 Investigated Ensemble Configurations
1. **Configuration E1: Soft Voting (Equal Weights)**
   $$p_{ens}(x) = \frac{1}{M} \sum_{m=1}^{M} p_m(x)$$
2. **Configuration E2: Weighted Probability Fusion (WOA-inspired / Nelder-Mead optimization)**
   $$p_{ens}(x) = w_1 p_{\text{XGB}}(x) + w_2 p_{\text{LGBM}}(x) + w_3 p_{\text{RF}}(x), \quad \sum w_i = 1$$
3. **Configuration E3: Stacking via Out-of-Fold Meta-Learner**
   - *Leakage Prevention:* Level-0 predictions are generated strictly using $K$-fold Out-of-Fold (OOF) cross-validation. The meta-learner (Logistic Regression with $L_2$ regularization) trains **strictly** on OOF predictions, never on in-sample predictions.

### 2.2 Model & Ensemble Selection Methodology
Final model or ensemble selection is **not** governed by arbitrary or premature hard-coded numerical thresholds. Instead, selection is determined holistically through empirical comparison across multiple dimensions:
1. **Validation & Test Performance:** Predictive capability evaluated primarily via PR-AUC, Recall for rare failures, Precision, and F1-score across leakage-safe splits.
2. **Probability Calibration:** Reliability and trustworthiness of output failure probabilities measured by Brier score and reliability curves.
3. **Operational Utility:** Practical maintenance impact, warning lead time, false alarm avoidance, and deadline consistency.
4. **Model Stability & Robustness:** Variance across validation folds, resistance to input sensor noise, and consistency across machine operating conditions.
5. **Computational Cost & Maintainability:** Reasonable training and inference latency, computational resource footprint, and system architectural simplicity.

An ensemble (e.g., XGBoost + LightGBM weighted fusion or Stacking) will be retained if empirical evidence demonstrates that its combined performance, calibration, and stability justify the added architectural complexity. If standalone models achieve comparable effectiveness with superior simplicity and lower latency, the standalone model will be selected.

---

## 3. Probability Calibration Architecture

A raw output from a neural network or boosted tree is an arbitrary confidence score, not a true empirical probability. 

```
Raw Model Score (0.85)  ───►  [ Probability Calibration Layer ]  ───►  Calibrated Probability (0.71)
                               - Platt Sigmoid Scaling                 - Actual 71% empirical
                               - Isotonic Regression                    failure frequency
```

### 3.1 Calibration Methods Evaluated
1. **Platt Scaling (Sigmoid Calibration):**
   $$P(y=1 | f(x)) = \frac{1}{1 + \exp(A \cdot f(x) + B)}$$
   Fitted via maximum likelihood on an independent calibration validation split.
2. **Isotonic Regression:**
   Non-parametric isotonic fitting that enforces monotonic non-decreasing probability step functions. Suitable when sufficient validation samples ($> 1,000$) exist.

### 3.2 Verification
- Calibration quality is audited via **Brier Score** ($BS = \frac{1}{N}\sum (\hat{p}_i - y_i)^2$) and 10-bin **Reliability Curves**.
- The system persists both `raw_model_score` and `calibrated_probability` in database records, ensuring full auditability.

---

## 4. Failure Horizon & Remaining Useful Life (RUL) Blueprint

### 4.1 Modality Separation
```
                      ┌──────────────────────────────────────────────┐
                      │        FAILURE HORIZON / RUL ENGINE          │
                      └──────────────────────┬───────────────────────┘
                                             │
                       ┌─────────────────────┴────────────────────┐
                       ▼                                          ▼
          [ Continuous Clock-Time RUL ]              [ Cycle-Based Degradation ]
          - Dataset: PRONOSTIA (FEMTO-ST)            - Dataset: CNC Milling
          - Ground Truth: Hours to failure           - Ground Truth: Cuts to VB > 0.4mm
          - Unit: HOURS (decimal)                    - Unit: CYCLES (integer)
          - Regressors: RF, XGB, LGBM                - Regressors: RF, XGB, LGBM
```

### 4.2 Handling Datasets Without Run-to-Failure (e.g., AI4I 2020)
For datasets lacking run-to-failure lifespans, YANTRAASTRA **strictly forbids generating synthetic RUL numbers**. Instead, it maps risk into **Failure Horizon Classification Windows**:
- **Horizon Tier 0 (Normal):** Calibrated Risk $< 0.30 \implies$ No imminent failure window.
- **Horizon Tier 1 (Extended Window):** Calibrated Risk $0.30 - 0.70 \implies$ Failure probable within normal maintenance cycle ($\approx 48\text{ operating hours}$).
- **Horizon Tier 2 (Imminent Window):** Calibrated Risk $> 0.70 \implies$ Failure impending within immediate operating cycle ($\approx 12\text{ operating hours}$).

The UI explicitly displays the tag:
`HORIZON MODALITY: DISCRETE PROBABILISTIC WINDOW (AI4I)` vs. `HORIZON MODALITY: CONTINUOUS RUN-TO-FAILURE RUL (PRONOSTIA)`.

---

## 5. The Central Operational Calculation: Latest Safe Maintenance Start

### 5.1 The Mathematical Formulation
For every asset $i$ at telemetry timestamp $t$:

$$\text{Latest Safe Start}_i(t) = \text{Failure Horizon}_i(t) - \text{Maintenance Duration}_i - \text{Safety Buffer}_i$$

Where:
- $\text{Failure Horizon}_i(t)$: Estimated time (or cycles) remaining before functional breakdown occurs, output by the calibrated prognostic model.
- $\text{Maintenance Duration}_i$: Configured expected duration required to complete the maintenance procedure (e.g., tool insert swap, bearing replacement, spindle lubrication).
- $\text{Safety Buffer}_i$: Configured operational cushion to absorb transport delays, technician dispatch latency, tool staging, or stochastic degradation acceleration.

### 5.2 Unit Consistency Enforcement
- If Horizon is in **Hours**, Duration and Buffer **MUST be in Hours**.
- If Horizon is in **Cycles**, Duration and Buffer **MUST be in Cycles**.
- Mixing units (e.g., subtracting hours from cycles) raises a hard validation exception in the data layer.

### 5.3 Hierarchy of Configuration Precedence
Parameters are resolved via the following hierarchy:
1. **Asset Level:** Machine-specific override (e.g., `CNC-003.maintenance_duration = 4.5 hrs`).
2. **Type Level:** Machine Type default (e.g., `CNC_Milling.maintenance_duration = 3.0 hrs`).
3. **Plant Level:** Facility standard default (e.g., `Plant_01.safety_buffer = 1.0 hr`).
4. **Company Level:** Global corporate fallback default (e.g., `ABC_Corp.safety_buffer = 2.0 hrs`).

### 5.4 Edge Case Policy: Negative Maintenance Window ($\text{Horizon} < \text{Duration} + \text{Buffer}$)
If an unexpected accelerated degradation causes:
$$\text{Failure Horizon}_i(t) < \text{Maintenance Duration}_i + \text{Safety Buffer}_i$$
The computed deadline would mathematically be negative ($\text{Latest Safe Start} < 0$).

**YANTRAASTRA Safety Policy:**
1. The system **never outputs a negative countdown clock** (e.g., "-2.4 hours").
2. The asset is immediately transitioned to **`OVERDUE / EMERGENCY INTERVENTION`** state.
3. The remaining window is clamped to:
   $$\text{Remaining Safe Window} = \max\left(0.0, \, \text{Failure Horizon} - \text{Maintenance Duration}\right)$$
4. A high-priority escalation event is dispatched indicating that the safety buffer has been completely breached and unplanned breakdown risk is imminent.

---

## 6. Dynamic Recalculation Engine

The core innovation of YANTRAASTRA is that the maintenance schedule is **adaptive, not static**.

```
[ New Telemetry Stream Reading (t) ]
                 │
                 ▼
[ Feature Pipeline Snapshot ]
                 │
                 ▼
[ Calibrated Model Risk p(t) ]
                 │
                 ▼
[ Updated Failure Horizon H(t) ]
                 │
                 ▼
[ Recompute Latest Safe Start LSS(t) = H(t) - D - B ]
                 │
                 ▼
[ Compare LSS(t) against LSS(t-1) ]
                 ├── If |Δ LSS| > Threshold: Record Deadline Revision Event
                 └── If LSS(t) crosses tier threshold: Trigger Alert State Transition
```

Every prediction, calculated horizon, and latest safe start is recorded immutably in the `PredictionHistory` table. This provides complete audit trails of how machine health and deadlines evolved over time.

---

## 7. Operational Alert States & Escalation Hierarchy

| Alert State | Trigger Condition | Operational Meaning | Dispatch Action |
| :--- | :--- | :--- | :--- |
| **GREEN** | Risk $< 0.30$ AND LSS $> 24\text{ hrs}$ (or $> 50\text{ cycles}$) | Normal baseline operation. No intervention required. | Telemetry dashboard logging only. |
| **YELLOW** | Risk $0.30 - 0.60$ OR LSS $\in [12, 24]\text{ hrs}$ | Incipient wear detected. Plan maintenance in next shift. | Dashboard + In-App notification + Digest Email. |
| **ORANGE** | Risk $0.60 - 0.80$ OR LSS $\in [4, 12]\text{ hrs}$ | Significant degradation. Stage replacement parts & schedule technician. | Dashboard + Urgent Email + SMS to lead technician. |
| **RED** | Risk $> 0.80$ OR LSS $\in [0, 4]\text{ hrs}$ | Critical failure impending. Immediate dispatch required. | Dashboard + Immediate SMS + Plant Manager Alert. |
| **OVERDUE** | LSS $\le 0$ OR Buffer Breached | Safe start deadline passed. Risk of catastrophic in-cut breakdown. | High-priority emergency broadcast across all channels. |

### Anti-Spam & Hysteresis Rules
To prevent technician alert fatigue:
1. **Cooldown Window:** No duplicate SMS/Email for identical alert state within 60 minutes.
2. **State Transition Filter:** Alerts dispatch immediately upon state elevation (e.g., YELLOW $\to$ ORANGE), but de-escalation requires 3 consecutive stable readings.
3. **Deduplication Key:** Hash of `(machine_id, alert_state, active_horizon_bin)`.

---

## 8. Explainable AI (SHAP) Protocol

### 8.1 Method
- TreeSHAP (`shap.TreeExplainer`) executed on tree-based models (XGBoost, LightGBM, Random Forest).
- Extracts local feature contributions for individual machine telemetry snapshots:
  $$f(x) = \phi_0 + \sum_{j=1}^{M} \phi_j(x)$$
  where $\phi_j(x)$ represents the contribution of feature $j$ to the log-odds or predicted probability.

### 8.2 Scientific Attribution Policy
- **Required UI Terminology:**
  *"Features contributing to the model's elevated failure risk estimate"*
- **Strictly Prohibited Terminology:**
  *"SHAP proves the physical root cause of machine breakdown."*
  (SHAP quantifies statistical model reliance, not mechanical causality.)
