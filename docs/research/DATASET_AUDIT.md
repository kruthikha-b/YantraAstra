# YANTRAASTRA: Dataset Audit & Feasibility Analysis
**Document ID:** YA-DOC-RES-002  
**Author:** YANTRAASTRA Research Implementation Team  
**Date:** October 2026  
**Status:** Approved / Grounded in Empirical Dataset Schemas  

---

## 1. Executive Summary

A critical failure mode in predictive maintenance engineering is treating heterogeneous datasets interchangeably or forcing a dataset to support tasks outside its physical recording design. 

This audit evaluates four candidate datasets:
1. **AI4I 2020 Predictive Maintenance Dataset** (UCI Machine Learning Repository; Base Paper dataset).
2. **CNC Milling Tool Wear Dataset (`FeatureAndMetadata_Milling.csv`)** (Paper 3 dataset; Matsuura MC-510V testbed).
3. **PRONOSTIA (FEMTO-ST Bearing Degradation Dataset)** (Paper 11 dataset; IEEE PHM 2012 Prognostic Challenge).
4. **Industrial 3D-Printer Multivariate Monitoring Dataset** (Literature supporting dataset for streaming IoT anomaly detection).

Every column, unit, sampling frequency, failure definition, and leakage vector is documented below. Where attributes or metadata are missing in the raw sources, they are explicitly marked as **"Not available in the source."**

---

## 2. Dataset 1: AI4I 2020 Predictive Maintenance Dataset (Base Paper)

### 2.1 Origin and Physical Context
- **Source:** UCI Machine Learning Repository (Stephan Matzka, 2020).
- **Physical Context:** Synthetic manufacturing milling process reflecting real-world equipment behavior. Generated via Monte Carlo and mathematical equations governing tool wear, power dissipation, and torque strain.
- **Total Records:** 10,000 instances.
- **Class Imbalance:** 339 failure records (3.39% failure rate), 9,661 normal operating records (96.61%).

### 2.2 Exact Schema and Attribute Audit

| Column Name | Raw Type | Physical Unit | Range / Values | Physical Meaning & Verification |
| :--- | :--- | :--- | :--- | :--- |
| `UDI` | Integer | None | 1 to 10,000 | Row index / record sequence. |
| `Product ID` | String | None | e.g., `M14860`, `L47181`, `H31245` | Quality variant indicator (`L`, `M`, `H`) concatenated with serial number. |
| `Type` | Categorical | None | `L` (50%), `M` (30%), `H` (20%) | Product quality variant: Low (50%), Medium (30%), High (20%). Dictates tool wear increment rates. |
| `Air temperature [K]` | Float | Kelvin ($K$) | 295.3 to 304.5 K | Ambient room temperature; generated via random walk around 300 K. |
| `Process temperature [K]` | Float | Kelvin ($K$) | 305.7 to 313.8 K | Machining zone temperature; generated via random walk, approximately $T_{air} + 10\text{ K}$. |
| `Rotational speed [rpm]` | Integer | Revolutions / min | 1,168 to 2,886 rpm | Spindle rotation speed; inversely calculated from nominal power of 2860 W with Gaussian noise. |
| `Torque [Nm]` | Float | Newton-meters ($Nm$) | 3.8 to 76.6 Nm | Spindle resistance torque; normally distributed around 40 Nm with standard deviation 10 Nm. |
| `Tool wear [min]` | Integer | Minutes ($min$) | 0 to 253 min | Cumulative contact time of the active cutting insert. Increments by 2, 3, or 5 min per operation; resets to 0 upon replacement. |
| `Machine failure` | Binary | $\{0, 1\}$ | 0 (9,661), 1 (339) | Binary failure target: 1 if ANY failure condition occurred during this record. |
| `TWF` | Binary | $\{0, 1\}$ | 0 (9,954), 1 (46) | **Tool Wear Failure:** Triggered when cumulative tool wear reaches 200–240 min. |
| `HDF` | Binary | $\{0, 1\}$ | 0 (9,885), 1 (115) | **Heat Dissipation Failure:** Triggered when $\Delta T = T_{process} - T_{air} < 8.6\text{ K}$ AND speed $< 1380\text{ rpm}$. |
| `PWF` | Binary | $\{0, 1\}$ | 0 (9,905), 1 (95) | **Power Failure:** Triggered when mechanical power $P = \tau \times \omega < 3500\text{ W}$ or $> 9000\text{ W}$. |
| `OSF` | Binary | $\{0, 1\}$ | 0 (9,902), 1 (98) | **Overstrain Failure:** Triggered when tool wear $\times$ torque exceeds $11,000\text{ min}\cdot\text{Nm}$ ($L$), $12,000$ ($M$), or $13,000$ ($H$). |
| `RNF` | Binary | $\{0, 1\}$ | 0 (9,981), 1 (19) | **Random Failure:** Stochastic failure mode with independent 0.1% probability. |

### 2.3 Critical Assessment & Limitations
- **Machine Identity:** Distinct physical machine serial numbers are **Not available in the source**. The `UDI` is an arbitrary sequence, and `Product ID` identifies the manufactured workpiece, not the cutting machine.
- **Timestamp:** True wall-clock timestamps are **Not available in the source**. Observations are discrete sequential process runs.
- **RUL Support:** AI4I **does NOT support continuous Remaining Useful Life (RUL)**. While `Tool wear [min]` tracks tool usage, it is an input feature, not a target. Predicting time-to-failure in wall-clock hours is methodologically invalid because the underlying data generation is memoryless between tool resets.
- **Supported Role in YANTRAASTRA:** Primary dataset for **Failure Prediction Baseline**, multi-class failure mode classification, probability calibration, and horizon-window decision validation.

---

## 3. Dataset 2: CNC Milling Dataset (`FeatureAndMetadata_Milling.csv`, Paper 3)

### 3.1 Origin and Physical Context
- **Source:** NASA Ames Prognostics Data Repository / UC Berkeley Machining Testbed (Agogino & Goebel). Evaluated in Shen et al. (Paper 3).
- **Physical Context:** Industrial milling operations conducted on a Matsuura MC-510V machining center using KC710 carbide inserts milling 1080 cast iron and steel blocks under varying depth of cut ($DOC$) and feed rates.
- **Total Records:** 968 machining cuts / samples across 14 physical cutting tools.
- **Target Classes:** 4 wear categories based on ISO flank wear criteria ($VB$):
  1. *Healthy:* $VB \le 0.15\text{ mm}$ (244 samples)
  2. *Slight Wear:* $0.15 < VB \le 0.25\text{ mm}$ (241 samples)
  3. *Moderate Wear:* $0.25 < VB \le 0.40\text{ mm}$ (239 samples)
  4. *Severe Wear:* $VB > 0.40\text{ mm}$ (244 samples; end-of-life/failure state).

### 3.2 Exact Schema and Attribute Audit

| Column / Feature Group | Physical Source | Physical Unit | Extracted Features | Leakage Risk & Status |
| :--- | :--- | :--- | :--- | :--- |
| `Tool Number` | Metadata | Tool index (1–14) | Physical tool ID used for machining cut. | **Group Identifier:** Must be used for Leave-One-Tool-Out split; remove from features. |
| `Sample/order ID` | Metadata | Sequential cut index | Index of the cut within the tool lifecycle. | **Direct Leakage:** Must be removed ($r = 0.704$). |
| `NumberOfCycle` | Metadata | Integer count | Cumulative cycle counter. | **Direct Leakage:** Must be removed ($r = 0.776$). |
| `CycleToFailure` | Metadata | Cycles | Remaining cycles until tool $VB > 0.40\text{ mm}$. | **Direct Leakage Target:** Cannot be an input feature ($r = 0.812$). |
| `CycleToFailureNormalized` | Target / Metadata | Normalized $[0, 1]$ | Degradation progress percentage. | **Direct Target:** Used to construct wear class labels. |
| `Vibration Spindle X, Y, Z` | Accelerometers | Acceleration ($m/s^2$ or $g$) | RMS, SD, Peak, Kurtosis, Skewness, Crest Factor, Shape Factor. | **Valid Predictor:** Validated sensor features. |
| `Vibration Table X, Y, Z` | Accelerometers | Acceleration ($m/s^2$ or $g$) | RMS, SD, Peak, Kurtosis, Skewness, Crest Factor, Shape Factor. | **Valid Predictor:** Captures cutting chattering dynamics. |
| `Current Spindle Motor` | Hall Effect Sensors | Amperes ($A$) | RMS, Mean, SD, Crest Factor, Form Factor. | **Valid Predictor:** Reflects spindle motor cutting torque load. |
| `Current Table Feed Motors` | Hall Effect Sensors | Amperes ($A$) | RMS, Mean, SD, Crest Factor. | **Valid Predictor:** Reflects axis feed thrust resistance. |
| `Process Parameters` | CNC Controller | $mm$, $mm/min$ | Axial Depth of Cut (ADOC), Radial Depth of Cut (RDOC), Workpiece Hardness. | **Valid Context:** Machine operational settings. |

### 3.3 Critical Assessment & Limitations
- **Data Leakage Hazard:** As proven in Shen et al. Table 9, any inclusion of cut indices, cycle counts, or normalized cycle positions yields artificially perfect accuracy (99.9%+) because the model memorizes the countdown clock rather than learning physical tool wear physics.
- **RUL Support:** Genuinely supports **Cycle-Based Remaining Useful Life (`CycleToFailure`)**. The remaining tool life is expressed in **Machining Cycles / Cuts**, NOT wall-clock hours.
- **Supported Role in YANTRAASTRA:** Primary dataset for **Tool Degradation & Cycle-Based Progression**, multi-class wear classification, Boruta-RF feature selection, and Leave-One-Tool-Out validation.

---

## 4. Dataset 3: PRONOSTIA Bearing Degradation Dataset (Paper 11)

### 4.1 Origin and Physical Context
- **Source:** FEMTO-ST Institute (Besançon, France); IEEE PHM 2012 Prognostic Challenge. Evaluated in Pujatti et al. (Paper 11).
- **Physical Context:** Accelerated run-to-failure degradation testing of miniature ball bearings under varying radial loads (4,000 N to 5,000 N) and rotational speeds (1,500 rpm to 1,800 rpm).
- **Total Experiments:** 17 complete run-to-failure bearing lifespans.
- **Sampling Frequency:** Raw vibration sampled at 25.6 kHz for 0.1 seconds every 10 seconds (2,560 data points per sample buffer).

### 4.2 Exact Schema and Attribute Audit

| Column / Channel | Physical Source | Physical Unit | Recording Method | RUL Ground Truth Status |
| :--- | :--- | :--- | :--- | :--- |
| `Horiz_Acc` | Piezoelectric Accelerometer | $g$ ($9.81\text{ m/s}^2$) | Radial horizontal vibration at 25.6 kHz. | Primary indicator of outer-race/cage defect resonance. |
| `Vert_Acc` | Piezoelectric Accelerometer | $g$ ($9.81\text{ m/s}^2$) | Radial vertical vibration at 25.6 kHz. | Secondary confirmation channel. |
| `Temperature` | RTD Sensor | $^\circ C$ | Bearing outer ring surface temperature. | Thermal rise during catastrophic pre-seizure phase. |
| `Timestamp / Elapsed Time` | System Clock | Seconds ($s$) / Hours ($hr$) | Exact duration from experiment ignition to seizure. | **Ground-Truth RUL:** True continuous remaining hours: $RUL(t) = t_{failure} - t$. |
| `Operating Condition` | Test Rig Control | Speed (rpm), Load (N) | Operating Regime 1 (1800 rpm, 4kN), Regime 2 (1650 rpm, 4.2kN), Regime 3 (1500 rpm, 5kN). | Domain adaptation / operating condition context. |

### 4.3 Critical Assessment & Limitations
- **RUL Support:** **PRONOSTIA is the ONLY dataset among the candidates that genuinely supports continuous time-to-failure (RUL in hours/seconds)**. Because every bearing is run until total mechanical seizure ($>20g$), true remaining operating time is known exactly for every time step.
- **Volume & Processing:** Raw data comprises millions of high-frequency samples; requires statistical feature extraction (RMS, peak-to-peak, kurtosis, crest factor) over 0.1s sliding buffers.
- **Supported Role in YANTRAASTRA:** Primary research dataset for **Genuine Continuous RUL Estimation**, Health Index regression, and run-to-failure dynamic deadline recomputation.

---

## 5. Dataset 4: Industrial 3D-Printer Multivariate Monitoring Dataset

### 5.1 Origin and Physical Context
- **Source:** Industrial additive manufacturing sensor testbed (FDM 3D printer condition monitoring).
- **Physical Context:** Continuous time-series recording of extrusion temperature, bed temperature, stepper motor currents, vibration, and feed rates during multi-hour print jobs.
- **Sampling Rate:** 1 Hz continuous time-series stream.

### 5.2 Exact Schema and Attribute Audit

| Channel Name | Physical Source | Physical Unit | Operational Range | Role in YANTRAASTRA |
| :--- | :--- | :--- | :--- | :--- |
| `timestamp` | Wall-clock RTC | ISO-8601 UTC | Millisecond precision | Real-time stream time-series ordering. |
| `nozzle_temp` | Thermistor | $^\circ C$ | 180 to 250 $^\circ C$ | Continuous thermal stability monitoring. |
| `bed_temp` | Thermistor | $^\circ C$ | 50 to 90 $^\circ C$ | Heatbed thermal equilibrium. |
| `extruder_current` | Current Shunt | $mA$ | 400 to 1200 $mA$ | Filament back-pressure / clogging detection. |
| `axis_vibration_rms` | MEMS IMU | $m/s^2$ | 0.05 to 4.5 $m/s^2$ | Mechanical rail friction and belt slippage. |
| `feed_rate` | G-Code Controller | $mm/s$ | 20 to 120 $mm/s$ | Operational speed baseline. |

### 5.3 Critical Assessment & Limitations
- **Failure Ground Truth:** Print failures (clogging, layer shift) are sparse; well-suited for multivariate anomaly detection and streaming REST ingestion, but lacks standardized run-to-failure benchmarks.
- **Supported Role in YANTRAASTRA:** Supporting dataset for **Continuous Sensor Stream Ingestion, Sliding Buffer Validation, and REST API Testing**.

---

## 6. Synthesis: Dataset Capability & Feasibility Matrix

| Candidate Dataset | Failure Prediction (Binary/Multi-class) | Failure Horizon / Continuous RUL | Cycle-Based Degradation | Real-Time REST Streaming Support | Recommended Research Role in YANTRAASTRA |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **AI4I 2020 (Base Paper)** | **YES (Primary)** | NO (Discrete window only) | NO | YES (Simulated telemetry) | **Base Paper Reproduction, Classification Benchmark, Calibration, SHAP.** |
| **CNC Milling (`FeatureAndMetadata`)** | **YES (Multi-class)** | NO (Cycles, not hours) | **YES (Primary)** | YES (Cut-by-cut ingestion) | **Manufacturing Tool Degradation, Boruta Feature Selection, Cycle Deadline Engine.** |
| **PRONOSTIA (FEMTO-ST)** | YES (Health Index $< 0.2$) | **YES (Primary Continuous RUL)** | YES (Window buffers) | YES (Window stream) | **Continuous RUL Regression, Health Index Curve, Dynamic Clock Deadline Engine.** |
| **3D-Printer Stream** | YES (Anomaly score) | NO | NO | **YES (Primary Stream)** | **Continuous IoT REST API Ingestion & Dynamic Monitoring Stress-Testing.** |
