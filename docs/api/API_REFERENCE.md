# YANTRAASTRA REST API Reference (`v1`)

Base URL: `/api/v1`

All responses are formatted in JSON with consistent structure.  
Errors return standard JSON envelopes with explicit error codes and messages.

---

## 1. System Health & Metadata

### `GET /api/v1/health`
Checks operational liveness of the service.
- **Authentication**: None
- **Authorization**: Public
- **Request Body**: None
- **Response `200 OK`**:
```json
{
  "status": "ok",
  "service": "yantraastra"
}
```

---

## 2. Authentication & User Management

### `POST /api/v1/auth/login`
Authenticates a user and issues an HMAC-SHA256 JWT access token.
- **Authentication**: None
- **Request Body**:
```json
{
  "email": "engineer@plant.io",
  "password": "SecurePassword123!"
}
```
- **Response `200 OK`**:
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
  "user": {
    "id": 1,
    "email": "engineer@plant.io",
    "full_name": "Hans Weber",
    "role": "MAINTENANCE_ENGINEER",
    "company_id": 1
  }
}
```
- **Errors**: `400 Bad Request`, `401 Unauthorized`

### `POST /api/v1/auth/register`
Registers a new user account. Bootstrap registration is permitted when 0 users exist; subsequent registrations require `ADMIN`.
- **Authentication**: Bearer JWT (unless bootstrapping initial admin)
- **Authorization**: `ADMIN`
- **Request Body**:
```json
{
  "company_id": 1,
  "email": "technician@plant.io",
  "password": "Password123!",
  "full_name": "Technician Name",
  "role": "MAINTENANCE_ENGINEER",
  "plant_ids": [1]
}
```
- **Response `201 Created`**: Returns created user metadata.
- **Errors**: `400 Bad Request`, `403 Forbidden`, `409 Conflict`

### `GET /api/v1/auth/me`
Retrieves authenticated user profile.
- **Authentication**: Bearer JWT
- **Response `200 OK`**: User profile object.

---

## 3. Companies & Plants

### `POST /api/v1/companies`
Creates an enterprise company tenant.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`
- **Request Body**: `{"name": "Precision Dynamics"}`
- **Response `201 Created`**: Company object.

### `GET /api/v1/companies`
Lists companies with pagination.
- **Authentication**: Bearer JWT

### `GET /api/v1/companies/<id>`
Retrieves single company.

### `PATCH /api/v1/companies/<id>`
Updates company name.
- **Authorization**: `ADMIN`

### `POST /api/v1/plants`
Creates a plant facility under a company.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`
- **Request Body**:
```json
{
  "company_id": 1,
  "name": "Plant Alpha",
  "location": "Stuttgart, Germany"
}
```

### `GET /api/v1/plants/<id>`
Retrieves plant details.

### `PATCH /api/v1/plants/<id>`
Updates plant facility details.
- **Authorization**: `ADMIN`, `PLANT_MANAGER`

### `GET /api/v1/companies/<id>/plants`
Lists all plants belonging to a company.

---

## 4. Machine Types & Machines

### `POST /api/v1/machine-types`
Creates a machine type with default operational and degradation parameters.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`
- **Request Body**:
```json
{
  "name": "CNC_MILLING_STATION",
  "description": "5-axis milling center",
  "default_maintenance_duration": 15.0,
  "default_safety_buffer": 5.0,
  "default_yellow_threshold": 50.0,
  "default_orange_threshold": 25.0,
  "default_red_threshold": 10.0,
  "default_unit": "cycles"
}
```

### `GET /api/v1/machine-types`
Lists all registered machine types.

### `GET /api/v1/machine-types/<id>`
Retrieves machine type details.

### `POST /api/v1/machines`
Registers a persistent physical machine asset.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`, `PLANT_MANAGER`
- **Request Body**:
```json
{
  "machine_id": "MILL-PHYSICAL-001",
  "name": "Milling Station 1",
  "machine_type_id": 1,
  "plant_id": 1,
  "manufacturer": "DMG MORI",
  "model": "CMX 600V",
  "installation_date": "2024-01-15T00:00:00",
  "operational_status": "ACTIVE"
}
```
- **Semantic Rule**: `machine_id` is the physical asset identifier. AI4I Product ID (`L47230`) must NOT be passed as `machine_id`.

### `GET /api/v1/machines`
Lists physical machines with pagination and filtering.
- **Query Parameters**: `plant_id`, `machine_type_id`, `status`, `risk_state`, `page`, `page_size`.

### `GET /api/v1/machines/<machine_id>`
Retrieves physical machine operational metadata.

### `PATCH /api/v1/machines/<machine_id>`
Updates machine asset operational status or parameters.
- **Authorization**: `ADMIN`, `PLANT_MANAGER`

### `DELETE /api/v1/machines/<machine_id>`
Decommissions and removes a machine asset.
- **Authorization**: `ADMIN`

---

## 5. Maintenance Configuration (Hierarchical)

Precedence: `Machine Override` → `Machine Type` → `Plant Default` → `Company Default` → `System/ML Default`.

- `GET /api/v1/machines/<machine_id>/maintenance-config`
- `PUT /api/v1/machines/<machine_id>/maintenance-config`
- `GET /api/v1/machine-types/<id>/maintenance-config`
- `PUT /api/v1/machine-types/<id>/maintenance-config`
- `GET /api/v1/plants/<id>/maintenance-config`
- `PUT /api/v1/plants/<id>/maintenance-config`

**Request Body (PUT)**:
```json
{
  "unit": "hours",
  "maintenance_duration": 6.0,
  "safety_buffer": 2.0,
  "yellow_threshold": 24.0,
  "orange_threshold": 12.0,
  "red_threshold": 4.0,
  "risk_threshold_override": 0.70,
  "cooldown_seconds": 3600.0
}
```

---

## 6. Telemetry Ingestion

### `POST /api/v1/machines/<machine_id>/telemetry`
Ingests a single sensor telemetry frame for a verified physical asset.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`, `PLANT_MANAGER`, `MAINTENANCE_ENGINEER`
- **Request Body**:
```json
{
  "Product ID": "L47180",
  "Air temperature [K]": 298.1,
  "Process temperature [K]": 308.6,
  "Rotational speed [rpm]": 1551,
  "Torque [Nm]": 42.8,
  "Tool wear [min]": 0,
  "timestamp": 1700000001.0
}
```
- **Response `201 Created`**: Telemetry record with separate `machine_id` and `source_record_id`.

### `POST /api/v1/telemetry/bulk`
Ingests batch telemetry via CSV upload.
- **Form-data or text/csv**: CSV file or body containing headers matching sensor schemas.

### `POST /api/v1/telemetry/ingest`
Streaming/REST ingestion endpoint for external IoT gateways and message queues.

---

## 7. Production ML Prediction & History

### `POST /api/v1/machines/<machine_id>/predict`
Executes end-to-end production ML pipeline:
1. Feature extraction and domain physical interaction engineering.
2. Calibrated failure probability prediction.
3. Degradation horizon estimation (PRONOSTIA hours, CNC cycles).
   - **AI4I Protection**: Never produces fake RUL hours. Returns `horizon_value: null`, `horizon_type: "NOT_SUPPORTED"`, `latest_safe_start: null`.
4. TreeSHAP attribution calculation.
5. Adaptive Latest Safe Start (LSS = Horizon - Duration - Buffer).
6. Alert state transition and audit logging.
- **Authentication**: Bearer JWT
- **Authorization**: `ADMIN`, `PLANT_MANAGER`, `MAINTENANCE_ENGINEER`
- **Request Body**: Telemetry frame with optional `explain: true`.
- **Response `200 OK`**:
```json
{
  "prediction_id": 1,
  "machine_id": "MILL-AI4I-001",
  "source_record_id": "L47180",
  "source_id_type": "PRODUCT_ID",
  "failure_probability_raw": 0.0215,
  "failure_probability_calibrated": 0.0084,
  "is_failure_predicted": false,
  "prediction_state": "GREEN",
  "horizon_value": null,
  "horizon_unit": null,
  "horizon_type": "NOT_SUPPORTED",
  "latest_safe_start": null,
  "latest_safe_start_unit": null,
  "safe_window_remaining": null,
  "alert_state": "GREEN",
  "status_summary": "Nominal operations: Calibrated failure risk 0.84%. Continuous horizon not supported for dataset.",
  "shap_explanation": {
    "method": "TreeSHAP",
    "base_value": -3.42,
    "top_features": [
      {
        "feature": "Rotational speed [rpm]",
        "attribution": -0.452,
        "direction": "DECREASES_FAILURE_RISK"
      }
    ]
  },
  "model_version": "LightGBM_Physical_Enhanced_Classifier:1.0.0",
  "timestamp": 1700000001.0
}
```

### `GET /api/v1/machines/<machine_id>/predictions`
Retrieves historical prediction logs. Supports filtering by `alert_state`, `model_version`, `start_time`, `end_time`.

### `GET /api/v1/predictions/<prediction_id>`
Retrieves single prediction with full SHAP attributions and horizon record.

---

## 8. Alerts & Escalation

### `GET /api/v1/alerts`
Lists active and historical alerts.
- **Query Filters**: `machine_id`, `alert_state`, `status` (`ACTIVE`, `ACKNOWLEDGED`, `RESOLVED`), `severity`.

### `GET /api/v1/alerts/<id>`
Retrieves single alert record.

### `PATCH /api/v1/alerts/<id>/acknowledge`
Marks alert as ACKNOWLEDGED by user.
- **Authorization**: `ADMIN`, `PLANT_MANAGER`, `MAINTENANCE_ENGINEER`

### `PATCH /api/v1/alerts/<id>/resolve`
Marks alert as RESOLVED by user.
- **Authorization**: `ADMIN`, `PLANT_MANAGER`, `MAINTENANCE_ENGINEER`

---

## 9. Maintenance Work Orders

### `POST /api/v1/maintenance`
Creates a work order.
- **Request Body**:
```json
{
  "machine_id": "CNC-MILL-002",
  "title": "Tool Inserts Inspection",
  "predicted_deadline": 25.0,
  "deadline_unit": "cycles",
  "technician": "Hans Weber"
}
```

### `GET /api/v1/maintenance`
Lists work orders with pagination and filtering by `machine_id` and `status`.

### `GET /api/v1/maintenance/<id>`
Retrieves single work order.

### `PATCH /api/v1/maintenance/<id>`
Updates work order status (`SCHEDULED` → `IN_PROGRESS` → `COMPLETED` / `CANCELLED`).
- **Post-Maintenance Rule**: Completing a work order does NOT reset machine risk to zero. Subsequent incoming telemetry genuinely determines health state.

---

## 10. Deadline Revision History

### `GET /api/v1/machines/<machine_id>/deadlines`
Exposes the immutable audit history of Latest Safe Start revisions:
- `old_deadline`, `new_deadline`, `revision_delta`, `trend` (`STABLE`, `ACCELERATING`, `DECELERATING`, `INITIAL`), `reason`.

---

## 11. Model Registry

### `GET /api/v1/models`
Returns registered production models and training metrics (`roc_auc`, `pr_auc`, `test_mae_cycles`, `test_rmse_hours`).

### `GET /api/v1/models/<model_id>`
Returns detailed model architecture, hyperparameters, and feature names.

---

## 12. Dashboard Overview

### `GET /api/v1/dashboard/summary`
Returns database-calculated plant overview:
- `total_machines`
- `risk_distribution` (`green`, `yellow`, `orange`, `red`, `overdue`)
- `machines_requiring_attention`
- `active_maintenance_work_orders`
- `active_alerts_count`

### `GET /api/v1/dashboard/machines`
Returns paginated machine cards with latest predictions, LSS, and alert state.

---

## Standard Error Response Format
All errors follow a unified structure:
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Machine 'MILL-999' not found.",
    "status": 404
  }
}
```
Supported status codes: `400`, `401`, `403`, `404`, `409`, `422`, `500`.
Internal file paths and stack traces are never leaked in responses.
