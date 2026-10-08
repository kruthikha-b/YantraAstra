"""
YANTRAASTRA Backend Integration and Functional Tests
Tests 15 to 38 covering:
- Telemetry Ingestion (Single, Bulk CSV, Streaming)
- Production ML API (Classification, Probability Calibration, AI4I Non-Fabrication, CNC Cycles, TreeSHAP)
- Adaptive Maintenance & Lifecycle (LSS, Alert Transitions, Work Orders, Non-Zeroing Post-Maintenance)
- Dashboard Aggregations, Filtering, and Pagination
- HTTP Security & Error Handlers (400, 401, 403, 404, 422)
"""

import pytest
import time
from backend.app import create_app
from backend.extensions import db
from backend.models.auth import Company, Plant, Role, User
from backend.models.machine import MachineType, Machine
from backend.models.telemetry import TelemetryRecord
from backend.models.maintenance import Alert, MaintenanceWorkOrder, DeadlineRevision
from backend.models.ml import Prediction
from backend.services.auth_service import AuthService
from backend.utils.auth import generate_token


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        AuthService.seed_roles()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def api_setup(app):
    with app.app_context():
        company = AuthService.create_company("Precision Dynamics GmbH")
        plant = AuthService.create_plant(company.id, "Plant 1", location="Frankfurt")

        admin = AuthService.register_user(
            company_id=company.id,
            email="admin@precision.io",
            password="AdminPassword123!",
            full_name="Admin User",
            role_name=Role.ADMIN,
        )
        engineer = AuthService.register_user(
            company_id=company.id,
            email="engineer@precision.io",
            password="EngineerPassword123!",
            full_name="Maintenance Engineer",
            role_name=Role.MAINTENANCE_ENGINEER,
        )
        viewer = AuthService.register_user(
            company_id=company.id,
            email="viewer@precision.io",
            password="ViewerPassword123!",
            full_name="Viewer User",
            role_name=Role.VIEWER,
        )

        admin_token = generate_token(admin.id, Role.ADMIN, company.id)
        engineer_token = generate_token(engineer.id, Role.MAINTENANCE_ENGINEER, company.id)
        viewer_token = generate_token(viewer.id, Role.VIEWER, company.id)

        # Create Machine Types
        mtype_milling = MachineType(
            name="AI4I_MILLING_STATION",
            description="Milling machine monitored by AI4I sensor suite",
            default_maintenance_duration=6.0,
            default_safety_buffer=2.0,
            default_unit="hours",
        )
        mtype_cnc = MachineType(
            name="CNC_CUTTING_MILL",
            description="CNC Mill tracking discrete cutting cycles",
            default_maintenance_duration=15.0,
            default_safety_buffer=5.0,
            default_yellow_threshold=50.0,
            default_orange_threshold=25.0,
            default_red_threshold=10.0,
            default_unit="cycles",
        )
        db.session.add_all([mtype_milling, mtype_cnc])
        db.session.commit()

        # Create Machines
        m_milling = Machine(
            machine_id="MILL-AI4I-001",
            name="Milling Unit 001",
            machine_type_id=mtype_milling.id,
            plant_id=plant.id,
            manufacturer="DMG MORI",
            model="CMX 600V",
            operational_status=Machine.STATUS_ACTIVE,
            risk_state=Machine.RISK_GREEN,
        )
        m_cnc = Machine(
            machine_id="CNC-MILL-002",
            name="CNC Unit 002",
            machine_type_id=mtype_cnc.id,
            plant_id=plant.id,
            manufacturer="Haas",
            model="VF-2",
            operational_status=Machine.STATUS_ACTIVE,
            risk_state=Machine.RISK_GREEN,
        )
        db.session.add_all([m_milling, m_cnc])
        db.session.commit()

        return {
            "company_id": company.id,
            "plant_id": plant.id,
            "admin_token": admin_token,
            "engineer_token": engineer_token,
            "viewer_token": viewer_token,
            "milling_machine_id": "MILL-AI4I-001",
            "cnc_machine_id": "CNC-MILL-002",
        }


# =========================================================================
# Telemetry Ingestion Tests (15-19)
# =========================================================================

def test_15_valid_telemetry_ingestion(client, api_setup):
    """Test 15: Valid single telemetry record ingestion."""
    payload = {
        "Product ID": "L47180",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
        "timestamp": 1700000001.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["telemetry"]["machine_id"] == api_setup["milling_machine_id"]
    assert data["telemetry"]["source_record_id"] == "L47180"
    assert data["telemetry"]["source_id_type"] == "PRODUCT_ID"


def test_16_invalid_telemetry_payload(client, api_setup):
    """Test 16: Malformed telemetry payload triggers 400 Bad Request."""
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        data="invalid-non-json-string",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"]["code"] == "BAD_REQUEST"


def test_17_bulk_csv_validation(client, api_setup):
    """Test 17: Ingestion of bulk telemetry via CSV upload."""
    csv_data = (
        "machine_id,Product ID,Air temperature [K],Process temperature [K],Rotational speed [rpm],Torque [Nm],Tool wear [min],timestamp\n"
        f"{api_setup['milling_machine_id']},L47181,298.2,308.7,1408,46.3,3,1700000002.0\n"
        f"{api_setup['milling_machine_id']},L47182,298.1,308.5,1498,49.4,5,1700000003.0\n"
    )
    res = client.post(
        "/api/v1/telemetry/bulk",
        headers={"Authorization": f"Bearer {api_setup['admin_token']}"},
        data=csv_data,
        content_type="text/csv",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["ingested_count"] == 2
    assert data["errors_count"] == 0


def test_18_unknown_machine_telemetry(client, api_setup):
    """Test 18: Ingesting telemetry for a non-existent machine returns 404."""
    payload = {
        "Product ID": "L47185",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
    }
    res = client.post(
        "/api/v1/machines/NON-EXISTENT-MACHINE/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 404
    data = res.get_json()
    assert data["error"]["code"] == "NOT_FOUND"


def test_19_duplicate_telemetry_handling(client, api_setup):
    """Test 19: Duplicate telemetry with identical timestamp triggers 409 Conflict."""
    payload = {
        "Product ID": "L47190",
        "Air temperature [K]": 298.5,
        "Process temperature [K]": 309.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 10,
        "timestamp": 1700000100.0,
    }
    # First post succeeds
    res1 = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res1.status_code == 201

    # Second post with identical timestamp conflicts
    res2 = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res2.status_code == 409
    data = res2.get_json()
    assert data["error"]["code"] == "CONFLICT"


# =========================================================================
# Production ML API Tests (20-25)
# =========================================================================

def test_20_prediction_endpoint(client, api_setup):
    """Test 20: ML prediction endpoint executes inference successfully."""
    payload = {
        "Product ID": "L47180",
        "Type": "L",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
        "timestamp": 1700000200.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert "failure_probability_raw" in data
    assert "failure_probability_calibrated" in data
    assert "alert_state" in data
    assert "shap_explanation" in data
    assert data["machine_id"] == api_setup["milling_machine_id"]
    assert data["source_record_id"] == "L47180"


def test_21_calibrated_probability_validity(client, api_setup):
    """Test 21: Calibrated probability is within [0.0, 1.0] and strictly well-formed."""
    payload = {
        "Product ID": "L47182",
        "Type": "L",
        "Air temperature [K]": 298.9,
        "Process temperature [K]": 309.1,
        "Rotational speed [rpm]": 2861,
        "Torque [Nm]": 4.6,
        "Tool wear [min]": 143,
        "timestamp": 1700000210.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    p_cal = data["failure_probability_calibrated"]
    assert 0.0 <= p_cal <= 1.0
    assert isinstance(p_cal, float)


def test_22_ai4i_unsupported_horizon_behavior(client, api_setup):
    """
    Test 22: CRITICAL SCIENTIFIC INTEGRITY:
    AI4I tabular telemetry MUST NOT produce continuous RUL hours.
    horizon_value must be null, horizon_unit null, horizon_type NOT_SUPPORTED, latest_safe_start null.
    """
    payload = {
        "Product ID": "L47180",
        "Type": "L",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
        "timestamp": 1700000220.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["horizon_value"] is None
    assert data["horizon_unit"] is None
    assert data["horizon_type"] == "NOT_SUPPORTED"
    assert data["latest_safe_start"] is None


def test_23_cnc_cycle_horizon_preservation(client, api_setup):
    """
    Test 23: CNC cutting horizon must be preserved strictly in cycles (not hours).
    """
    payload = {
        "Product ID": "CNC-RECORD-101",
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 50,
        "override_horizon_value": 45.0,
        "override_horizon_unit": "cycles",
        "timestamp": 1700000230.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["horizon_value"] == 45.0
    assert data["horizon_unit"] == "cycles"
    assert data["horizon_type"] == "RUL_CYCLES"
    assert data["latest_safe_start_unit"] == "cycles"
    # LSS = Horizon (45) - Duration (15) - Buffer (5) = 25 cycles
    assert data["latest_safe_start"] == 25.0


def test_24_shap_attribution_response(client, api_setup):
    """Test 24: SHAP response contains method, base value, and ranked feature attributions."""
    payload = {
        "Product ID": "L47180",
        "Type": "L",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
        "explain": True,
        "timestamp": 1700000240.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    shap = data["shap_explanation"]
    assert shap["method"] == "TreeSHAP"
    assert "top_features" in shap
    assert len(shap["top_features"]) > 0
    top_feat = shap["top_features"][0]
    assert "feature" in top_feat
    assert "attribution" in top_feat


def test_25_model_version_api(client, api_setup):
    """Test 25: GET /api/v1/models exposes production model registry metadata."""
    res = client.get("/api/v1/models", headers={"Authorization": f"Bearer {api_setup['viewer_token']}"})
    assert res.status_code == 200
    data = res.get_json()
    assert "models" in data
    assert len(data["models"]) >= 3  # Classification, PRONOSTIA, CNC
    model_names = [m["model_name"] for m in data["models"]]
    assert "LightGBM_Physical_Enhanced_Classifier" in model_names


# =========================================================================
# Adaptive Maintenance & Lifecycle Tests (26-30)
# =========================================================================

def test_26_lss_calculation_and_persisted_prediction(client, api_setup):
    """
    Test 26: Latest Safe Start = Horizon - Duration - Buffer.
    Verifies that the prediction is persisted and queryable.
    """
    payload = {
        "Product ID": "CNC-RECORD-102",
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 50,
        "override_horizon_value": 60.0,
        "override_horizon_unit": "cycles",
        "timestamp": 1700000260.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    pred_id = data["prediction_id"]

    # Query prediction detail endpoint
    detail_res = client.get(
        f"/api/v1/predictions/{pred_id}",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
    )
    assert detail_res.status_code == 200
    detail_data = detail_res.get_json()["prediction"]
    assert detail_data["horizon"]["latest_safe_start"] == 40.0  # 60 - 15 - 5 = 40 cycles


def test_27_alert_transitions_and_escalation(client, api_setup):
    """
    Test 27: Telemetry with imminent deadline triggers alert state transition.
    """
    # Safe window remaining = 22 - 15 - 5 = 2 cycles <= red threshold (10 cycles) -> RED state
    payload = {
        "Product ID": "CNC-CRITICAL-01",
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 200,
        "override_horizon_value": 22.0,
        "override_horizon_unit": "cycles",
        "timestamp": 1700000270.0,
    }
    res = client.post(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["alert_state"] == "RED"

    # Verify Alert was created in database
    alerts_res = client.get(
        f"/api/v1/alerts?machine_id={api_setup['cnc_machine_id']}",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
    )
    assert alerts_res.status_code == 200
    alerts = alerts_res.get_json()["items"]
    assert len(alerts) >= 1
    assert alerts[0]["alert_state"] == "RED"


def test_28_deadline_revision_history(client, api_setup):
    """
    Test 28: Historical changes in LSS are preserved and exposed via deadlines API.
    """
    # Prediction 1: Horizon 80 cycles -> LSS 60
    p1 = {
        "Product ID": "CNC-REV-01",
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 10,
        "override_horizon_value": 80.0,
        "override_horizon_unit": "cycles",
        "timestamp": 1700000281.0,
    }
    client.post(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=p1,
    )

    # Prediction 2: Horizon 50 cycles -> LSS 30 (acceleration)
    p2 = {
        "Product ID": "CNC-REV-02",
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 30,
        "override_horizon_value": 50.0,
        "override_horizon_unit": "cycles",
        "timestamp": 1700000282.0,
    }
    client.post(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=p2,
    )

    deadlines_res = client.get(
        f"/api/v1/machines/{api_setup['cnc_machine_id']}/deadlines",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
    )
    assert deadlines_res.status_code == 200
    revs = deadlines_res.get_json()["items"]
    assert len(revs) >= 2
    latest_rev = revs[0]
    assert latest_rev["new_deadline"] == 30.0
    assert latest_rev["old_deadline"] == 60.0
    assert latest_rev["trend"] == "ACCELERATING"


def test_29_work_order_lifecycle(client, api_setup):
    """
    Test 29: Maintenance work order transitions:
    SCHEDULED -> IN_PROGRESS -> COMPLETED.
    """
    # Create work order
    wo_create_res = client.post(
        "/api/v1/maintenance",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={
            "machine_id": api_setup["milling_machine_id"],
            "title": "Spindle Bearing Replacement",
            "predicted_deadline": 24.0,
            "deadline_unit": "hours",
            "technician": "Hans Weber",
        },
    )
    assert wo_create_res.status_code == 201
    wo = wo_create_res.get_json()["work_order"]
    wo_id = wo["work_order_id"]
    assert wo["status"] == "SCHEDULED"

    # Start work order
    start_res = client.patch(
        f"/api/v1/maintenance/{wo_id}",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={"status": "IN_PROGRESS"},
    )
    assert start_res.status_code == 200
    assert start_res.get_json()["work_order"]["status"] == "IN_PROGRESS"

    # Complete work order
    comp_res = client.patch(
        f"/api/v1/maintenance/{wo_id}",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={"status": "COMPLETED", "notes": "Replaced bearings, aligned spindle."},
    )
    assert comp_res.status_code == 200
    assert comp_res.get_json()["work_order"]["status"] == "COMPLETED"


def test_30_post_maintenance_behavior_no_artificial_zeroing(client, api_setup, app):
    """
    Test 30: Completing a maintenance work order does NOT artificially force risk state to GREEN.
    Subsequent telemetry genuinely determines machine risk state.
    """
    # 1. Force RED risk state via high failure risk telemetry
    high_risk_payload = {
        "Product ID": "L47200",
        "Type": "L",
        "Air temperature [K]": 304.5,
        "Process temperature [K]": 313.2,
        "Rotational speed [rpm]": 1168,
        "Torque [Nm]": 68.0,
        "Tool wear [min]": 240,
        "timestamp": 1700000300.0,
    }
    client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=high_risk_payload,
    )

    with app.app_context():
        m = Machine.query.filter_by(machine_id=api_setup["milling_machine_id"]).first()
        assert m.risk_state == "RED"

    # 2. Create and complete work order
    wo_res = client.post(
        "/api/v1/maintenance",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={"machine_id": api_setup["milling_machine_id"], "title": "Overhaul"},
    )
    wo_id = wo_res.get_json()["work_order"]["work_order_id"]
    client.patch(
        f"/api/v1/maintenance/{wo_id}",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={"status": "COMPLETED"},
    )

    # 3. Verify risk is STILL RED (not artificially zeroed)
    with app.app_context():
        m_after = Machine.query.filter_by(machine_id=api_setup["milling_machine_id"]).first()
        assert m_after.risk_state == "RED"

    # 4. Now send fresh, healthy telemetry -> genuinely drives state to GREEN
    healthy_payload = {
        "Product ID": "L47201",
        "Type": "L",
        "Air temperature [K]": 298.1,
        "Process temperature [K]": 308.6,
        "Rotational speed [rpm]": 1551,
        "Torque [Nm]": 42.8,
        "Tool wear [min]": 0,
        "timestamp": 1700000310.0,
    }
    client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/predict",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json=healthy_payload,
    )
    with app.app_context():
        m_fresh = Machine.query.filter_by(machine_id=api_setup["milling_machine_id"]).first()
        assert m_fresh.risk_state == "GREEN"


# =========================================================================
# Dashboard & Pagination Tests (31-33)
# =========================================================================

def test_31_dashboard_summary_aggregation(client, api_setup):
    """Test 31: GET /api/v1/dashboard/summary computes actual real database totals."""
    res = client.get("/api/v1/dashboard/summary", headers={"Authorization": f"Bearer {api_setup['viewer_token']}"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_machines"] >= 2
    assert "risk_distribution" in data
    assert "green" in data["risk_distribution"]
    assert "active_maintenance_work_orders" in data


def test_32_dashboard_machine_filtering(client, api_setup):
    """Test 32: GET /api/v1/dashboard/machines supports filtering by plant and risk state."""
    res = client.get(
        f"/api/v1/dashboard/machines?plant_id={api_setup['plant_id']}&risk_state=GREEN",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert "items" in data
    for item in data["items"]:
        assert item["risk_state"] == "GREEN"


def test_33_pagination_structure_and_limits(client, api_setup):
    """Test 33: Pagination returns page, page_size, total_items, has_next, has_prev."""
    res = client.get(
        "/api/v1/machines?page=1&page_size=1",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["items"]) == 1
    pag = data["pagination"]
    assert pag["page"] == 1
    assert pag["page_size"] == 1
    assert pag["total_items"] >= 2
    assert pag["has_next"] is True
    assert pag["has_prev"] is False


# =========================================================================
# Security & Error Handling Tests (34-38)
# =========================================================================

def test_34_error_400_bad_request(client, api_setup):
    """Test 34: 400 Bad Request on missing mandatory fields."""
    res = client.post(
        "/api/v1/machines",
        headers={"Authorization": f"Bearer {api_setup['admin_token']}"},
        json={"name": "Incomplete Machine"},  # missing machine_id, plant_id, machine_type_id
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"]["code"] == "BAD_REQUEST"


def test_35_error_401_unauthorized(client):
    """Test 35: 401 Unauthorized on missing token or invalid signature."""
    res = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": "Bearer invalid.token.signature"},
    )
    assert res.status_code == 401
    data = res.get_json()
    assert data["error"]["code"] == "UNAUTHORIZED"


def test_36_error_403_forbidden(client, api_setup):
    """Test 36: 403 Forbidden when VIEWER attempts to create machine."""
    res = client.post(
        "/api/v1/machines",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
        json={"machine_id": "TEST-01", "name": "Test", "machine_type_id": 1, "plant_id": 1},
    )
    assert res.status_code == 403
    data = res.get_json()
    assert data["error"]["code"] == "FORBIDDEN"


def test_37_error_404_not_found(client, api_setup):
    """Test 37: 404 Not Found on querying non-existent machine."""
    res = client.get(
        "/api/v1/machines/DOES-NOT-EXIST-999",
        headers={"Authorization": f"Bearer {api_setup['viewer_token']}"},
    )
    assert res.status_code == 404
    data = res.get_json()
    assert data["error"]["code"] == "NOT_FOUND"


def test_38_error_422_unprocessable_entity(client, api_setup):
    """Test 38: 422 Unprocessable Entity when numeric timestamp format is invalid."""
    res = client.post(
        f"/api/v1/machines/{api_setup['milling_machine_id']}/telemetry",
        headers={"Authorization": f"Bearer {api_setup['engineer_token']}"},
        json={"timestamp": "not-a-timestamp-number"},
    )
    assert res.status_code == 422
    data = res.get_json()
    assert data["error"]["code"] == "UNPROCESSABLE_ENTITY"
