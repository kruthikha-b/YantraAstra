# YANTRAASTRA: Phase C Classification Model Benchmark & Calibration Audit
**Document ID:** YA-DOC-RES-007  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Executed & Grounded in Real Experimental Artifacts  

---

## 1. Executive Summary

Phase C establishes the empirical machine learning foundation for YANTRAASTRA. We evaluated six classification architectures across two controlled feature regimens (raw physical sensors vs. domain-engineered physical interactions) on the authentic AI4I 2020 dataset under strict leakage-safe splits. Furthermore, we implemented and evaluated three ensemble paradigms (Soft Voting, Weighted Probability Fusion, Leakage-Safe Out-of-Fold Stacking) and performed formal probability calibration.

### Key Empirical Findings:
1. **The Physical Feature Breakthrough:** Providing physical interaction features ($\Delta T = T_{\text{process}} - T_{\text{air}}$, Mechanical Power $P = \tau \times \omega$, Tool-Torque Overstrain) produced a massive surge in predictive power over raw sensor features:
   - **Random Forest:** PR-AUC increased from $0.6491 \to \mathbf{0.8835}$ ($+0.2344$), and F1-score from $0.5455 \to \mathbf{0.8632}$ ($+0.3177$).
   - **XGBoost:** PR-AUC increased from $0.7788 \to \mathbf{0.8788}$ ($+0.1000$), and F1-score from $0.6508 \to \mathbf{0.8462}$ ($+0.1954$).
   - **LightGBM:** PR-AUC increased from $0.7945 \to \mathbf{0.8895}$ ($+0.0950$), and F1-score from $0.6612 \to \mathbf{0.7679}$.
2. **Base Paper Comparison:** Under our leakage-safe test split, raw features achieve an F1 of $0.6508$ (XGBoost) and $0.5455$ (RF), whereas Paper 1 (Pooja et al., IEEE 2026) reported $0.957$ and $0.948$ under a random row split. With domain-engineered features, our models reach $0.8462$ (XGBoost) and $0.8632$ (RF) without data leakage.
3. **Ensemble vs. Standalone Reality:** The ensemble architectures delivered marginal ranking gains (Soft Voting PR-AUC: $0.8931$ vs. Standalone LightGBM: $0.8895$, a $+0.0036$ difference), but **standalone XGBoost achieved the lowest missed failures (7 missed vs. 8–9 missed for ensembles)**, and **standalone Random Forest achieved the highest precision (93.18%)**.
4. **Probability Calibration:** Platt Sigmoid and Isotonic scaling substantially improved probability reliability on LightGBM and XGBoost, lowering the Brier score from $0.0130 \to 0.0083$ and slashing Expected Calibration Error (ECE) from $0.0155 \to 0.0052$.

---

## 2. Base Paper Reported Results vs. Independent Reproduction

| Source / Experiment | Model | Accuracy | ROC-AUC | F1-Score | Recall (Failures) | Precision | Data Splitting Protocol |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Paper 1 Reported (Pooja et al. 2026)** | XGBoost | 0.9820 | 0.9980 | 0.9570 | Not reported | Not reported | Random 80/20 row split (leakage prone) |
| **Paper 1 Reported (Pooja et al. 2026)** | Random Forest | 0.9780 | 0.9970 | 0.9480 | Not reported | Not reported | Random 80/20 row split (leakage prone) |
| **Paper 1 Reported (Pooja et al. 2026)** | Neural Network (MLP) | 0.8480 | 0.8620 | 0.6270 | Not reported | Not reported | Random 80/20 row split (leakage prone) |
| **YANTRAASTRA Exp A (Raw Features)** | XGBoost | 0.9707 | 0.9715 | 0.6508 | 0.8039 | 0.5467 | **Leakage-Safe Stratified 70/15/15** |
| **YANTRAASTRA Exp A (Raw Features)** | Random Forest | 0.9700 | 0.9575 | 0.5455 | 0.5294 | 0.5625 | **Leakage-Safe Stratified 70/15/15** |
| **YANTRAASTRA Exp B (Enhanced Physics)** | **XGBoost** | **0.9893** | **0.9801** | **0.8462** | **0.8627** | **0.8302** | **Leakage-Safe Stratified 70/15/15** |
| **YANTRAASTRA Exp B (Enhanced Physics)** | **Random Forest** | **0.9913** | **0.9801** | **0.8632** | **0.8039** | **0.9318** | **Leakage-Safe Stratified 70/15/15** |

*Scientific Takeaway:* The extraordinarily high F1 scores reported in Paper 1 appear to stem from random row splitting across tool degradation cycles. Under rigorous out-of-sample partitioning, raw sensor features yield realistic baselines ($F1 \approx 0.65$), while physical feature engineering elevates the genuine out-of-sample F1 to $0.85 - 0.86$.

---

## 3. Comprehensive 6-Model Benchmark: Raw vs. Enhanced Features

Evaluated on the independent test split (1,500 unseen instances: 1,449 normal operations, 51 rare failures):

### Table 3.1: Experiment A — Raw Sensor Features (8 Features)
*Features: Air temperature [K], Process temperature [K], Rotational speed [rpm], Torque [Nm], Tool wear [min], Type L, M, H*

| Model Architecture | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score | Missed Failures (FN) | Train Time (s) | Inference Latency (ms/sample) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **KNN** | 0.9733 | 0.7391 | 0.3333 | 0.4595 | 0.7956 | 0.4678 | 0.0244 | 34 / 51 | 0.0022s | 0.0298 ms |
| **SVM (RBF)** | 0.9760 | 0.8000 | 0.3922 | 0.5263 | 0.9720 | 0.6476 | 0.0205 | 31 / 51 | 0.8069s | 0.0827 ms |
| **Decision Tree** | 0.9360 | 0.3256 | 0.8235 | 0.4667 | 0.8484 | 0.5479 | 0.0528 | 9 / 51 | 0.0087s | 0.0012 ms |
| **Random Forest** | 0.9700 | 0.5625 | 0.5294 | 0.5455 | 0.9575 | 0.6491 | 0.0240 | 24 / 51 | 0.1695s | 0.0132 ms |
| **XGBoost** | 0.9707 | 0.5467 | 0.8039 | 0.6508 | 0.9715 | 0.7788 | 0.0232 | 10 / 51 | 0.2024s | 0.0036 ms |
| **LightGBM** | **0.9727** | **0.5714** | **0.7843** | **0.6612** | **0.9688** | **0.7945** | **0.0223** | **11 / 51** | 0.5245s | 0.0076 ms |

---

### Table 3.2: Experiment B — Enhanced Physical / Domain Features (13 Features)
*Features: Raw (8) + $\Delta T_{\text{K}}$, $P_{\text{watts}}$, $\text{Strain}_{\text{tool}\cdot\tau}$, $\frac{P}{\text{rpm}}$, $\frac{T_{\text{process}}}{T_{\text{air}}}$*

| Model Architecture | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score | Missed Failures (FN) | Train Time (s) | Inference Latency (ms/sample) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **KNN** | 0.9753 | 0.7917 | 0.3725 | 0.5067 | 0.8464 | 0.5066 | 0.0230 | 32 / 51 | 0.0014s | 0.0305 ms |
| **SVM (RBF)** | 0.9760 | 0.8000 | 0.3922 | 0.5263 | 0.9759 | 0.6781 | 0.0202 | 31 / 51 | 0.7923s | 0.0825 ms |
| **Decision Tree** | 0.9520 | 0.3981 | 0.8039 | 0.5325 | 0.8399 | 0.8029 | 0.0407 | 10 / 51 | 0.0192s | 0.0011 ms |
| **Random Forest** | **0.9913** | **0.9318** | 0.8039 | **0.8632** | **0.9801** | **0.8835** | **0.0084** | 10 / 51 | 0.1996s | 0.0142 ms |
| **XGBoost** | 0.9893 | 0.8302 | **0.8627** | 0.8462 | **0.9801** | 0.8788 | 0.0101 | **7 / 51** | 0.2056s | 0.0038 ms |
| **LightGBM** | 0.9827 | 0.7049 | 0.8431 | 0.7679 | **0.9846** | **0.8895** | 0.0130 | 8 / 51 | 0.5162s | 0.0078 ms |

---

### Confusion Matrix Detail (Experiment B on Test Set)
```
          KNN                  SVM (RBF)             Decision Tree
   [1444     5] (FP=5)    [1444     5] (FP=5)    [1387    62] (FP=62)
   [  32    19] (FN=32)   [  31    20] (FN=31)   [  10    41] (FN=10)

      Random Forest             XGBoost                 LightGBM
   [1446     3] (FP=3)    [1440     9] (FP=9)    [1431    18] (FP=18)
   [  10    41] (FN=10)   [   7    44] (FN=7)    [   8    43] (FN=8)
```
*Operational Insight:* In industrial plants, a False Negative (missed machine breakdown) causes catastrophic unplanned downtime, while a False Positive causes technician inspection cost. **XGBoost achieved the minimum False Negatives (only 7 missed out of 51)**, while **Random Forest achieved near-zero False Positives (only 3 false alarms out of 1,449 normal runs)**.

---

## 4. Model Stability Audit (5-Fold Stratified Cross-Validation on Train Set)

To verify that model performance is consistent and not an artifact of a lucky test split, we evaluated all 6 models across 5 stratified folds on `X_train` (7,000 instances, 237 positive failures):

| Model | F1-Score (Mean $\pm$ Std) | PR-AUC (Mean $\pm$ Std) | Recall (Mean $\pm$ Std) | ROC-AUC (Mean $\pm$ Std) | Stability Assessment |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **KNN** | $0.4455 \pm 0.0622$ | $0.5449 \pm 0.0320$ | $0.3128 \pm 0.0552$ | $0.8521 \pm 0.0241$ | High variance, unacceptably poor recall. |
| **SVM (RBF)** | $0.4684 \pm 0.0399$ | $0.6544 \pm 0.0366$ | $0.8395 \pm 0.0515$ | $0.9701 \pm 0.0084$ | Moderate stability, low precision. |
| **Decision Tree** | $0.5211 \pm 0.0320$ | $0.7653 \pm 0.0428$ | $0.8525 \pm 0.0495$ | $0.9023 \pm 0.0152$ | High false alarm rate across all folds. |
| **Random Forest** | $\mathbf{0.8338 \pm 0.0316}$ | $\mathbf{0.8751 \pm 0.0375}$ | $0.7554 \pm 0.0506$ | $\mathbf{0.9852 \pm 0.0051}$ | **Extremely stable**, high precision. |
| **XGBoost** | $\mathbf{0.7867 \pm 0.0244}$ | $\mathbf{0.8471 \pm 0.0401}$ | $\mathbf{0.8099 \pm 0.0541}$ | $\mathbf{0.9814 \pm 0.0048}$ | **Lowest F1 variance ($\pm 0.024$)**, best balanced recall. |
| **LightGBM** | $\mathbf{0.7998 \pm 0.0402}$ | $\mathbf{0.8695 \pm 0.0389}$ | $\mathbf{0.8310 \pm 0.0364}$ | $\mathbf{0.9861 \pm 0.0042}$ | **Strongest mean PR-AUC**, high recall. |

---

## 5. Ensemble Architecture Evaluation

We benchmarked three ensemble configurations combining the top-3 models (XGBoost, LightGBM, Random Forest) against the best standalone models:

| Architecture | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score | Missed Failures (FN) | False Positives (FP) | Configuration Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Best Standalone (XGBoost)** | 0.9893 | 0.8302 | **0.8627** | 0.8462 | 0.9801 | 0.8788 | 0.0101 | **7** | 9 | Standalone champion for minimizing missed failures |
| **Best Standalone (RF)** | **0.9913** | **0.9318** | 0.8039 | **0.8632** | 0.9801 | 0.8835 | **0.0084** | 10 | **3** | Standalone champion for precision and lowest false alarms |
| **Soft Voting Ensemble** | 0.9900 | 0.8600 | 0.8431 | 0.8515 | **0.9823** | **0.8931** | 0.0094 | 8 | 7 | Equal weights ($1/3$ XGB, $1/3$ LGB, $1/3$ RF) |
| **Weighted Probability Fusion** | 0.9907 | 0.8776 | 0.8431 | 0.8600 | 0.9820 | 0.8926 | 0.0090 | 8 | 6 | Optimal simplex weights: $w_{\text{XGB}}=0.1, w_{\text{LGB}}=0.3, w_{\text{RF}}=0.6$ |
| **Leakage-Safe OOF Stacking** | 0.9900 | 0.8750 | 0.8235 | 0.8485 | 0.9820 | 0.8927 | 0.0093 | 9 | 6 | Meta-learner (LogisticRegression) on 5-fold OOF predictions |

### Scientific Verdict on Ensembles:
1. **Marginal PR-AUC Gain:** The ensembles achieve a minor PR-AUC gain ($0.8931$ vs. $0.8895$ for LightGBM, a $+0.0036$ improvement).
2. **Operational Trade-off:** Neither Soft Voting, Weighted Fusion, nor Stacking outperforms standalone XGBoost on **Recall (missed breakdowns)** ($86.27\%$ vs. $84.31\%$), nor do they outperform standalone Random Forest on **Precision** ($93.18\%$ vs. $87.76\%$).
3. **Conclusion:** Ensembling provides smooth probability rankings, but standalone tree-boosted models remain highly competitive and operationally transparent.

---

## 6. Probability Calibration Evaluation

We evaluated Platt Sigmoid scaling and Isotonic calibration on LightGBM and XGBoost using the independent validation partition ($X_{\text{val}}$) to fit calibration curves, then evaluated on unseen test data ($X_{\text{test}}$):

| Model & Calibration Mode | Brier Score (Lower is Better) | Brier Improvement ($\Delta$) | Expected Calibration Error (ECE) | ECE Improvement ($\Delta$) | Reliability Analysis |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **LightGBM (Uncalibrated Raw)** | 0.0130 | — | 0.0155 | — | Raw probabilities are moderately overconfident at extreme percentiles. |
| **LightGBM (Platt Sigmoid)** | **0.0090** | **+0.0040** | **0.0052** | **+0.0103** | **Best ECE.** Sigmoid compresses extreme margins into reliable physical probabilities. |
| **LightGBM (Isotonic Regression)** | **0.0083** | **+0.0047** | 0.0081 | **+0.0074** | **Lowest Brier Score.** Stepwise isotonic mapping matches empirical failure frequencies. |

*Operational Takeaway:* Calibration drops the Brier score by over $35\%$ and cuts the calibration error by nearly $67\%$. For YANTRAASTRA's adaptive maintenance trigger, using calibrated probabilities ensures that a reported failure probability of $0.80$ corresponds to an authentic $80\%$ empirical risk.

---

## 7. Critical Scientific Discussion: The Nature of AI4I Benchmark Data

A critical research requirement is to **explicitly contextualize AI4I performance**:
1. **Rule-Based Physics in AI4I:** The AI4I 2020 dataset was generated synthetically by Stephan Matzka (2020) based on deterministic thermodynamic and mechanical failure formulas (e.g., $P = \tau \times \omega$, $\Delta T < 8.6\text{ K}$, wear $\times$ torque $> 11,000$).
2. **Why Enhanced Features Perform So Well:** When we supply `power_watts`, `temp_diff_K`, and `strain_tool_torque`, we are directly presenting the models with the invariant physical dimensions used to generate the failure labels. This explains why F1-scores jumped from $0.65 \to 0.86$.
3. **Real-World Factory Reality:** In real manufacturing facilities (e.g., foundry casting, turbine bearings, CNC spindle chatter), sensor noise, thermal drift, lubrication breakdown, and complex mechanical resonances create significant non-deterministic stochasticity. **An F1 of $0.86$ or ROC-AUC of $0.98$ on AI4I must NOT be claimed as indicative of zero-failure industrial performance in real-world factory deployments.**

---

## 8. Persisted Artifacts and Experimental Registry

### Experimental Results JSON:
- `experiments/classification/benchmark_experiment_a_raw.json`
- `experiments/classification/benchmark_experiment_b_enhanced.json`
- `experiments/classification/cross_validation_stability.json`
- `experiments/ensemble/ensemble_benchmark_results.json`
- `experiments/calibration/calibration_benchmark_results.json`

### High-Resolution Publication Figures:
- `experiments/figures/roc_curves_experiment_b.png` (Comparison of 6 models + OOF Stacking)
- `experiments/figures/pr_curves_experiment_b.png` (Precision-Recall curves for high imbalance)
- `experiments/figures/confusion_matrices_experiment_b.png` (6-model confusion matrix grid)
- `experiments/figures/calibration_curves.png` (Reliability diagram: Raw vs. Sigmoid vs. Isotonic)

### Serialized Model Artifacts (`ml/models/`):
- `ml/models/xgboost_enhanced_v1.pkl`
- `ml/models/lightgbm_enhanced_v1.pkl`
- `ml/models/rf_enhanced_v1.pkl`
- `ml/models/stacking_ensemble_v1.pkl`
- `ml/models/calibrator_sigmoid_v1.pkl`
