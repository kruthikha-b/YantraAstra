# YANTRAASTRA Backend Architecture & System Design

```
+-----------------------------------------------------------+
|                      React Frontend                       |
|               (Dashboard, Visualizations, UI)             |
+-----------------------------------------------------------+
                             |
                             v [JSON over HTTPS / Bearer JWT]
+-----------------------------------------------------------+
|                   Flask REST API Layer                    |
|             (Application Factory, Thin Routes)            |
+-----------------------------------------------------------+
                             |
                             v
+-----------------------------------------------------------+
|                      Service Layer                        |
|  * AuthService             * MachineService               |
|  * TelemetryService        * MaintenanceConfigService     |
|  * MLPredictionService     * AlertService                 |
|  * WorkOrderService        * DashboardService             |
+-----------------------------------------------------------+
           |                                       |
           v                                       v
+---------------------+                 +---------------------+
|      ML Layer       |                 |   Database Layer    |
| (ml/ package truth) |                 |    (PostgreSQL /    |
| * Feature Eng.      |                 |    SQLite Engine)   |
| * Classification    |                 | * 16 Core Entities  |
| * RUL Horizon       |                 | * Alembic / Migrate |
| * Platt Sigmoid     |                 | * Auditable Logs    |
| * TreeSHAP          |                 | * Work Orders       |
| * LSS Engine        |                 | * Predictions       |
+---------------------+                 +---------------------+
```

---

## 1. Architectural Separation of Concerns: `backend/` vs `ml/`

A core architectural principle of YANTRAASTRA is that **`ml/` is the single source of truth for machine learning behavior, physical feature engineering, and predictive maintenance formulas**. The Flask backend **never duplicates ML algorithms**.

### `ml/` (Scientific & Predictive Inference Core)
- **`ml/features/`**: Domain physics feature extraction (rotational mechanical power, tool-strain interactions, thermal dissipation differentials).
- **`ml/preprocessing/`**: Trained scaling transformations (`ai4i_scaler.pkl`, `cnc_scaler.pkl`, `pronostia_scaler.pkl`).
- **`ml/calibration/`**: Empirical Platt Sigmoid calibrator (`calibrator_sigmoid_v1.pkl`) correcting probability miscalibration.
- **`ml/rul/`**: Degradation horizon estimation models (`pronostia_best_rul_model.pkl` in hours, `cnc_best_cycle_rul_model.pkl` in discrete cycles).
- **`ml/inference/unified_service.py`**: Production orchestration connecting validation $\to$ feature scaling $\to$ classification $\to$ horizon $\to$ TreeSHAP $\to$ Latest Safe Start.
- **`ml/maintenance/`**: Unit-aware adaptive maintenance decision engine:
  $$\text{Latest Safe Start (LSS)} = \text{Horizon} - \text{Duration} - \text{Buffer}$$
  and multi-state alert transitions (`GREEN`, `YELLOW`, `ORANGE`, `RED`, `OVERDUE`).

### `backend/` (Production REST & Operational Data Layer)
- **`backend/app.py`**: Application factory initializing configuration, extensions, blueprints, and database tables.
- **`backend/routes/`**: Thin REST API controllers handling request deserialization, authorization checks, and returning standard HTTP response codes (`/api/v1/`).
- **`backend/services/`**: Business transaction boundaries. `MLPredictionService` calls `UnifiedInferencePipeline` directly, persists results, and syncs physical machine states.
- **`backend/models/`**: 16 SQLAlchemy entities storing companies, plants, users, assets, raw telemetry, predictions, explanations, work orders, and deadline histories.

---

## 2. Strict Scientific & Identifier Integrity Rules

1. **Persistent Physical Asset Identifier (`machine_id`) vs Dataset Record Identifier (`source_record_id`)**:
   - `machine_id` is the persistent asset string assigned by plant operations (e.g., `MILL-PHYSICAL-001`, `CNC-LINE-B3`).
   - `source_record_id` is the dataset/source record ID (e.g. AI4I Product ID `L47230`, UDI `1`).
   - The backend strictly enforces that an AI4I Product ID is **never stored as a physical `machine_id`**.

2. **Strict Non-Fabrication of Continuous RUL on AI4I**:
   - Tabular cross-sectional AI4I data does not support continuous run-to-failure degradation curves.
   - For AI4I telemetry, the backend returns:
     - `horizon_value = null`
     - `horizon_unit = null`
     - `horizon_type = "NOT_SUPPORTED"`
     - `latest_safe_start = null`
   - Artificial time deadlines are never fabricated for AI4I.

3. **Strict Physical Unit Preservation**:
   - PRONOSTIA bearing degradation remains strictly in **hours**.
   - CNC milling degradation remains strictly in **discrete cutting cycles**.
   - CNC cycles are **never converted into hours**.

4. **Non-Zeroing Post-Maintenance Invariance**:
   - Completing a maintenance work order (`status = COMPLETED`) does **not** artificially force machine risk to zero or `GREEN`.
   - Subsequent genuine incoming telemetry through the ML pipeline updates the risk state.

---

## 3. Database Model & Relationship Architecture

The data model is normalized into 16 core entities:

1. **`Company`**: Enterprise tenant. Has many `Plant` entities and `User` accounts.
2. **`Plant`**: Operational manufacturing facility. Belongs to a `Company`, has many `Machine` assets.
3. **`User`**: Account with hashed password (`PBKDF2:SHA-256`), role assignment, and associated plants.
4. **`Role`**: Server-side RBAC permissions: `ADMIN`, `PLANT_MANAGER`, `MAINTENANCE_ENGINEER`, `VIEWER`.
5. **`MachineType`**: Asset class (e.g., `AI4I_MILLING_STATION`, `CNC_CUTTING_MILL`) containing default maintenance durations, buffers, and alert thresholds.
6. **`Machine`**: Persistent physical industrial asset. Belongs to `MachineType` and `Plant`. Tracks `operational_status` and `risk_state`.
7. **`TelemetryRecord`**: Sensor frames storing raw telemetry JSON, timestamp, and `source_record_id`.
8. **`ModelVersion`**: Registered production models and experimental validation metrics from `default_model_registry`.
9. **`Prediction`**: Inference event storing raw and calibrated failure probability, alert state, and status summary.
10. **`HorizonPrediction`**: 1-to-1 extension storing `horizon_value`, unit, type, and LSS (or null for AI4I).
11. **`PredictionExplanation`**: 1-to-1 extension storing local TreeSHAP attributions and ranking.
12. **`MaintenanceConfiguration`**: Multi-level configuration overrides (`Machine` $\to$ `Type` $\to$ `Plant` $\to$ `Company`).
13. **`DeadlineRevision`**: Historical log tracking changes in LSS, delta, and degradation acceleration trends.
14. **`Alert`**: Active or resolved alert incident with delivery channels and user acknowledgement timestamps.
15. **`MaintenanceWorkOrder`**: Work order tracking `SCHEDULED` $\to$ `IN_PROGRESS` $\to$ `COMPLETED` lifecycle.
16. **`Notification`**: Persistent dispatch records across `IN_APP`, `EMAIL`, and `SMS` ready for Phase J providers.

---

## 4. Security & Error Handling Architecture

- **Authentication**: Stateless HMAC-SHA256 JWT tokens. Token expiration and active user verification on every protected route.
- **Authorization**: `@require_roles(*roles)` decorator enforcing server-side privileges.
- **SQL Injection Prevention**: Full abstraction using SQLAlchemy 2.0 ORM query structures and parameterized queries.
- **Information Leakage**: Universal error handler intercepts all exceptions and returns standardized JSON envelopes (`400`, `401`, `403`, `404`, `409`, `422`, `500`). Python stack traces and sensitive database credentials are never exposed in responses.
