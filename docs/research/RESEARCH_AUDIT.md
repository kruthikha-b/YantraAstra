# YANTRAASTRA: Research Literature Audit
**Document ID:** YA-DOC-RES-001  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Approved / Grounded in Repository Evidence  

---

## 1. Executive Summary & Audit Scope

This document provides a rigorous, line-by-line audit of the research literature uploaded to the YANTRAASTRA repository (`docs/research/`). The purpose of this audit is to ground every architectural, mathematical, and algorithmic decision of the YANTRAASTRA predictive maintenance platform in verified scientific literature, preventing ungrounded assumptions, fabricated metrics, or invalid methodological shortcuts.

The three audited papers are:
1. **Paper 1 (Base Paper):** Pooja et al., *Predictive Maintenance in Manufacturing: Identify Potential Equipment Failures in Advance Using IoT Sensor Data and Anomaly Detection*, IEEE ICCECE 2026, DOI: `10.1109/ICCECE69715.2026.11493035`.
2. **Paper 3 (CNC Milling Benchmark):** Shen et al., *Intelligent sensor-based fault diagnosis and tool wear prediction for CNC milling using hybrid machine learning*, Springer Journal of Engineering and Applied Science 2026, DOI: `10.1186/s44147-026-01210-4`.
3. **Paper 11 (Prognostics & Real-Time Pipeline):** Pujatti et al., *Mopidip: a modular real-time pipeline for machinery diagnosis and prognosis based on deep learning algorithms*, Springer Journal of Big Data 2025, DOI: `10.1186/s40537-025-01123-8`.

---

## 2. Comprehensive Audit Matrix

| Dimension | Paper 1 (Pooja et al., IEEE 2026) | Paper 3 (Shen et al., Springer 2026) | Paper 11 (Pujatti et al., Springer 2025) |
| :--- | :--- | :--- | :--- |
| **Title** | *Predictive Maintenance in Manufacturing Identify Potential equipment failures in advance using IOT Sensor data and Anomaly Detection* | *Intelligent sensor-based fault diagnosis and tool wear prediction for CNC milling using hybrid machine learning* | *Mopidip: a modular real-time pipeline for machinery diagnosis and prognosis based on deep learning algorithms* |
| **Authors** | B. Pooja, P. Tejaswi, K. Shilpa, K. Varun, M. Divya Bharathi, K. Sai Krishna | Rundong Shen, Mei Liu, Jinyan Shi | Mattia Pujatti, Davide Calzà, Andrea Gobbi, Piergiorgio Svaizer, Marco Cristoforetti |
| **Year** | 2026 | 2026 | 2025 |
| **Publication Venue & DOI** | IEEE ICCECE 2026; DOI: `10.1109/ICCECE69715.2026.11493035` | *Journal of Engineering and Applied Science* (73:370); DOI: `10.1186/s44147-026-01210-4` | *Journal of Big Data* (12:82); DOI: `10.1186/s40537-025-01123-8` |
| **Problem Addressed** | Binary machine failure detection and failure-mode recognition in industrial machinery using tabular IoT sensors. | Multi-class tool condition monitoring (TCM) and flank wear progression in CNC milling operations. | Modular, edge-to-cloud streaming pipeline for diagnosis (fault classification) and prognosis (RUL estimation) across operating regimes. |
| **Dataset Utilized** | AI4I 2020 Predictive Maintenance Dataset (UCI ML Repository). | `FeatureAndMetadata_Milling.csv` (NASA/UC Berkeley milling testbed). | PRONOSTIA (FEMTO-ST accelerated bearing degradation) and Bonfiglioli industrial gearbox data. |
| **Dataset Size** | 10,000 records, 14 attributes. | 968 machining cuts across 14 cutting tools, 127 initial extracted features. | High-frequency run-to-failure vibration time-series (sampled at 25.6 kHz; 17 full bearing run-to-failure lifespans). |
| **Machine / Equipment Type** | Industrial milling equipment with 3 quality grades (L: 50%, M: 30%, H: 20%). | CNC Milling Machine (Matsuura MC-510V 3-axis machining center). | Rotating machinery: Bearing test rig (PRONOSTIA) and industrial planetary gearboxes (Bonfiglioli). |
| **Sensors & Features** | Air temperature [K], Process temperature [K], Rotational speed [rpm], Torque [Nm], Tool wear [min]. | Spindle and table 3-axis vibration (accelerometers) and motor current sensors (spindle load). | Radial and axial accelerometers (high-frequency vibration), acoustic emission, temperature. |
| **Target Variable(s)** | `Machine failure` (0/1 binary) and failure modes (`TWF`, `HDF`, `PWF`, `OSF`, `RNF`). | 4 tool wear states: Healthy, Slight Wear, Moderate Wear, Severe Wear (based on flank wear $VB$). | Health Index ($HI \in [0, 1]$) and Remaining Useful Life ($RUL$ in hours/minutes). |
| **Failure Definition** | Physical thresholds: $T_{diff} < 8.6\text{K}$ & low speed (HDF); $P \notin [3.5, 9\text{kW}]$ (PWF); wear $\times$ torque limit (OSF); wear $> 200\text{min}$ (TWF). | Tool flank wear $VB > 0.40\text{ mm}$ or physical cutter edge chipping/fracture. | Vibration acceleration exceeding $20g$ (destructive bearing breakdown threshold). |
| **Preprocessing** | Mean/median imputation, Min-Max scaling / standardization, IQR / Z-score outlier detection. | Mean imputation, Min-Max normalization, Z-score outlier filtering, strict progression proxy removal. | Bandpass filtering, sliding windowing, Min-Max scaling, domain adversarial alignment. |
| **Feature Engineering** | Minimal interaction terms; evaluated normalized raw physical variables. | Time-domain statistics (RMS, Kurtosis, Skewness, Crest Factor, Peak, Variance) across 12 vibration and current channels (127 features $\to$ 80 via Boruta-RF). | Digital Signal Processing (DSP) statistical features, Mel-Frequency Cepstral Coefficients (MFCC), Multi-Variational Autoencoders (multiVAE). |
| **Data Splitting** | 80/20 train/test split (Random row split; non-temporal). | 80/20 Stratified Split and Leave-One-Tool-Out (LOTO) cross-validation across 14 physical tools. | Run-to-failure split (distinct physical bearings allocated to source training and target domain testing). |
| **Models Evaluated** | Random Forest, XGBoost, MLPClassifier (Neural Network). | KNN, SVM, Decision Tree, Random Forest, LightGBM, XGBoost, CNN, LSTM, TCN, Transformer, Hybrid LGBM-XGB-WOA. | Conv2D, VAE, LSTM, Domain Adversarial Neural Network (DANN), Facebook Prophet for HI forecasting. |
| **Evaluation Metrics** | Accuracy, ROC-AUC, F1-score. | Accuracy, Precision, Recall, F1-score, ROC-AUC, Inference Latency (ms). | RUL prediction error at 30 min before failure, warning threshold error, inference latency. |
| **Reported Results** | XGBoost: Test Acc 0.982, ROC-AUC 0.998, F1 0.957. RF: Test Acc 0.978, ROC-AUC 0.997, F1 0.948. MLP: Test Acc 0.848, ROC 0.862, F1 0.627. | Hybrid LGBM-XGB-WOA: Acc 0.991, Precision 0.989, Recall 0.986, F1 0.987, ROC-AUC 0.992, Latency 0.79 ms. | Conv2D+VAE+LSTM: RUL error of $-0.05$ to $+0.04$ hours (within 3 minutes) at critical degradation points. |
| **RUL / TTF Capability** | **Not available in the source.** Zero RUL or lead-time estimation. | Cycle-based degradation (`CycleToFailureNormalized`); discrete cycle countdown, not continuous clock time. | **Genuinely supported.** Continuous hours-to-failure forecasting via Prophet extrapolation of Health Index. |
| **Real-Time Capability** | Conceptual UI mockup only (Fig. 5); no streaming ingestion or queue. | Latency benchmarked at 0.79 ms/sample; static dashboard mockup (Fig. 16–18). | Fully deployed streaming pipeline with MQTT/Kafka communication and sub-second ingestion. |
| **Major Limitations** | Random splitting induces temporal leakage; no calibration; no decision/action layer; no maintenance deadline. | Requires offline feature extraction; progression-proxy leakage must be strictly audited; no maintenance buffer calculation. | Deep architecture requires significant compute; linear degradation assumption on HI is an approximation; no maintenance action workflow. |
| **Relevance to YANTRAASTRA** | Serves as the primary **Base Paper** for IoT failure classification baseline and AI4I feature schema. | Provides the methodological standard for feature selection (Boruta), ensembling (LGBM+XGBoost), and leakage audits. | Provides the methodological standard for genuine run-to-failure RUL estimation on PRONOSTIA. |

---

## 3. Deep Paper-by-Paper Analysis

### 3.1 Paper 1 (Base Paper): Pooja et al. (IEEE ICCECE 2026)
- **Full Citation:** B. Pooja, P. Tejaswi, K. Shilpa, K. Varun, M. Divya Bharathi, and K. Sai Krishna, *"Predictive Maintenance in Manufacturing: Identify Potential Equipment Failures in Advance Using IoT Sensor Data and Anomaly Detection"*, 2026 International Conference on Computing, Electronics & Communications Engineering (ICCECE), pp. 1-6, IEEE, 2026. DOI: `10.1109/ICCECE69715.2026.11493035`.
- **Underlying Dataset:** AI4I 2020 Predictive Maintenance Dataset. While the authors describe the data as "collected by attaching IoT sensors to machinery", the dataset corresponds exactly to the synthetic industrial milling benchmark synthesized by Stephan Matzka (2020).
- **Reported Benchmark Performance:**
  - *XGBoost:* Accuracy = 98.2%, ROC-AUC = 99.8%, F1-Score = 95.7%.
  - *Random Forest:* Accuracy = 97.8%, ROC-AUC = 99.7%, F1-Score = 94.8%.
  - *Neural Network (MLP):* Accuracy = 84.8%, ROC-AUC = 86.2%, F1-Score = 62.7%.
- **Methodological Evaluation:**
  - *Strengths:* Clear articulation of the tabular IoT sensor monitoring paradigm; demonstrates that tree-based gradient boosting (XGBoost) dramatically outperforms standard dense neural networks on structured multivariate sensor tables.
  - *Critical Flaws:* 
    1. The paper uses a standard random 80/20 train/test split. Because tool wear progresses monotonically across tool life cycles, random row shuffling allows future tool wear states from the same tool usage cycle to leak into the training set.
    2. Hyperparameters are completely omitted from the text ("Not available in the source").
    3. The paper provides no probability calibration. A raw sigmoid output of 0.85 cannot be interpreted as a true 85% physical failure probability.
    4. The system ends with a static alert. There is no concept of maintenance lead time, maintenance execution duration, safety buffers, or scheduling.

### 3.2 Paper 3: Shen et al. (Springer J. Eng. Appl. Sci. 2026)
- **Full Citation:** Rundong Shen, Mei Liu, and Jinyan Shi, *"Intelligent sensor-based fault diagnosis and tool wear prediction for CNC milling using hybrid machine learning"*, *Journal of Engineering and Applied Science*, vol. 73, no. 370, pp. 1-42, 2026. DOI: `10.1186/s44147-026-01210-4`.
- **Underlying Dataset:** `FeatureAndMetadata_Milling.csv` (968 milling cut samples collected from 14 carbide cutting tools under diverse machining regimes).
- **Core Technical Contribution:**
  - *Rigorous Data Leakage Audit (Table 9):* Shen et al. explicitly audit predictor variables for target leakage. They demonstrate that variables like `CycleToFailureNormalized` ($r=1.0$), `CycleToFailure` ($r=0.812$), `NumberOfCycle` ($r=0.776$), and `Sample/order ID` ($r=0.704$) encode temporal progression directly into the features. They prove that these variables must be eliminated from the feature set.
  - *Leave-One-Tool-Out (LOTO) Validation (Table 12):* Validates generalization by holding out entire physical tools, achieving 0.983–0.993 accuracy across all held-out tools.
  - *Hybrid Ensembling:* Integrates LightGBM and XGBoost via probability fusion, optimized with Whale Optimization Algorithm (WOA), achieving 0.991 accuracy, 0.989 precision, 0.986 recall, 0.987 F1, and 0.992 ROC-AUC.
  - *Explainability (Table 11):* Applies Boruta feature importance ranking and SHAP mean absolute attribution, proving that spindle current variance and vibration RMS dominate tool-wear classification.
- **Methodological Evaluation:**
  - Shen et al. provide the exact methodological rigor missing in Paper 1 regarding leakage prevention, ensembling, and multi-class wear progression.

### 3.3 Paper 11: Pujatti et al. (Springer J. Big Data 2025)
- **Full Citation:** Mattia Pujatti, Davide Calzà, Andrea Gobbi, Piergiorgio Svaizer, and Marco Cristoforetti, *"Mopidip: a modular real-time pipeline for machinery diagnosis and prognosis based on deep learning algorithms"*, *Journal of Big Data*, vol. 12, no. 82, pp. 1-33, 2025. DOI: `10.1186/s40537-025-01123-8`.
- **Underlying Datasets:** PRONOSTIA (FEMTO-ST accelerated bearing degradation platform; 17 full run-to-failure bearing lifespans) and Bonfiglioli industrial gearboxes.
- **Core Technical Contribution:**
  - *Prognostics / RUL Formulation:* Maps physical sensor degradation into a normalized Health Index ($HI \in [1, 0]$). Employs domain adaptation to transfer degradation knowledge from run-to-failure historical sources to target assets. Extrapolates $HI$ downward to failure threshold using Facebook Prophet to generate true remaining hours of life.
  - *Modular Real-Time Streaming Architecture:* Ingests high-frequency sensor streams, processes sliding time windows, extracts DSP/latent features, and generates predictions with sub-second latency.
- **Methodological Evaluation:**
  - Proves conclusively that **true continuous Remaining Useful Life (RUL) requires run-to-failure lifecycle datasets (such as PRONOSTIA)**. Static single-measurement datasets (like AI4I) cannot support genuine RUL without synthetic fabrication.

---

## 4. Separation of Prior Art vs. YANTRAASTRA Extensions

| Dimension | Prior Art (Papers 1, 3, 11) | YANTRAASTRA Implementation | YANTRAASTRA Research Extension |
| :--- | :--- | :--- | :--- |
| **Classification Baseline** | Binary (Paper 1: RF, XGB, MLP) and Multi-class (Paper 3: LGBM, XGB). | Benchmarks 6 models: KNN, SVM, DT, RF, XGBoost, LightGBM on verified splits. | Direct empirical comparison against Paper 1 test metrics under leakage-free group splits. |
| **Ensembling** | LGBM + XGB weighted fusion (Paper 3). | Soft voting, weighted fusion, and Stacking with out-of-fold cross-validation. | Leakage-safe meta-learning layer with formal computational vs. accuracy trade-off audit. |
| **Probability Calibration** | Absent in all three papers (raw probabilities used). | Platt/Sigmoid and Isotonic probability calibration with Brier score validation. | Explicit separation between raw model confidence and calibrated physical failure probability. |
| **Failure Horizon / RUL** | Absent in Paper 1; cycle-based proxy in Paper 3; Prophet on HI in Paper 11. | Rigorous separation: Cycle-to-failure on CNC Milling; true continuous RUL on PRONOSTIA; failure horizon window on AI4I. | Explicit UI tagging of horizon modality (no converting cycles to hours without physical feed rate). |
| **Maintenance Trigger** | **Absent in all papers.** Stop at alert trigger or RUL point estimate. | Implements: $\text{Latest Safe Start} = \text{Failure Horizon} - \text{Maint. Duration} - \text{Safety Buffer}$. | **The Central YANTRAASTRA Contribution:** Dynamic recomputation of the intervention deadline upon new sensor stream arrival. |
| **Alert Escalation** | Static binary thresholds ($HI < 20\%$, $p > 0.5$). | 5-state operational hierarchy: GREEN, YELLOW, ORANGE, RED, OVERDUE. | Time-to-deadline shrinkage escalation with deduplication, cooldown, and multi-channel dispatch. |
| **Explainability** | SHAP in Paper 3; absent in Paper 1. | TreeSHAP waterfall and summary attributions integrated into real-time decision dashboard. | Explicit attribution policy: explaining model risk contributions, not claiming physical causation. |
| **Operational Integration** | Static dashboard screenshots or offline tables. | Full-stack REST API (Flask) + React SPA with bulk multi-machine CSV upload and stream API. | Closed-loop maintenance lifecycle: schedule $\to$ dispatch $\to$ execute $\to$ verify post-maintenance risk reset. |
