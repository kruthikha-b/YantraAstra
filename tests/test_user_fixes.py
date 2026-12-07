"""
Verification tests for multi-tenant onboarding isolation, plain-English alerts,
In-App-only notifications, machine-type dangers & maintenance guidance,
and downloadable PDF prediction reports.
"""

import pytest
from backend.app import create_app
from backend.extensions import db
from backend.models.machine import MachineType, Machine
from backend.services.auth_service import AuthService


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


def test_new_account_starts_clean_and_isolated(client, app):
    """New accounts must have 0 plants, 0 machines, 0 alerts, 0 notifications, and support CSV upload."""
    # Seed an existing company with a plant and machine
    with app.app_context():
        c1 = AuthService.create_company("Existing Corp")
        p1 = AuthService.create_plant(c1.id, "Existing Plant 1", location="Berlin")
        AuthService.register_user(c1.id, "old@existing.io", "Password123!", "Old Admin", "ADMIN", [p1.id])
        mtype = MachineType(name="AI4I_MILLING_STATION", default_unit="hours")
        db.session.add(mtype)
        db.session.flush()
        db.session.add(
            Machine(
                machine_id="EXISTING-M-01",
                name="Existing Machine",
                machine_type_id=mtype.id,
                plant_id=p1.id,
            )
        )
        db.session.commit()

    # Register a brand new account without specifying plant_name
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Fresh User",
            "email": "fresh@neworg.io",
            "password": "Password123!",
            "company_name": "Fresh Org",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.get_json()
    token = reg_data["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify plants, machines, alerts, notifications, work orders, users are all clean & isolated
    plants_res = client.get("/api/v1/plants", headers=headers).get_json()
    assert plants_res["items"] == []

    machines_res = client.get("/api/v1/machines", headers=headers).get_json()
    assert machines_res["items"] == []

    alerts_res = client.get("/api/v1/alerts", headers=headers).get_json()
    assert alerts_res["items"] == []

    notifs_res = client.get("/api/v1/notifications", headers=headers).get_json()
    assert notifs_res["items"] == []

    users_res = client.get("/api/v1/auth/users", headers=headers).get_json()
    assert len(users_res["users"]) == 1
    assert users_res["users"][0]["email"] == "fresh@neworg.io"

    # Duplicate company registration must be rejected
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Another User",
            "email": "another@neworg.io",
            "password": "Password123!",
            "company_name": "Fresh Org",
        },
    )
    assert dup_res.status_code == 409

    # Fresh user with 0 plants can upload CSV directly and auto-create plant & machine
    csv_data = (
        "machine_id,Product ID,Air temperature [K],Process temperature [K],Rotational speed [rpm],Torque [Nm],Tool wear [min],timestamp\n"
        "FRESH-MILL-01,L47180,298.1,308.6,1551,42.8,10,1700001000.0\n"
    )
    bulk_res = client.post(
        "/api/v1/telemetry/bulk?plant_name=Uploaded%20Plant",
        headers=headers,
        data=csv_data,
        content_type="text/csv",
    )
    assert bulk_res.status_code == 200
    assert bulk_res.get_json()["ingested_count"] == 1

    plants_after = client.get("/api/v1/plants", headers=headers).get_json()
    assert len(plants_after["items"]) == 1
    assert plants_after["items"][0]["name"] == "Uploaded Plant"

    machines_after = client.get("/api/v1/machines", headers=headers).get_json()
    assert len(machines_after["items"]) == 1
    assert machines_after["items"][0]["machine_id"] == "FRESH-MILL-01"


def test_in_app_only_notifications_plain_alerts_guidance_and_pdf(client, app):
    """Verify In-App only notifications, human-friendly alerts, machine guidance, and PDF download."""
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Plant Lead",
            "email": "lead@plantops.io",
            "password": "Password123!",
            "company_name": "PlantOps Inc",
            "plant_name": "North Site",
        },
    )
    assert reg_res.status_code == 201
    data = reg_res.get_json()
    token = data["token"]
    plant_id = data["plant"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Provider status should only expose in_app
    prov_res = client.get("/api/v1/notifications/provider-status", headers=headers).get_json()
    assert list(prov_res["providers"].keys()) == ["in_app"]

    # Create a PRONOSTIA machine type and machine
    mtype_res = client.post(
        "/api/v1/machine-types",
        headers=headers,
        json={"name": "PRONOSTIA_BEARING_RIG", "default_unit": "hours"},
    )
    assert mtype_res.status_code == 201
    mtype = mtype_res.get_json()["machine_type"]
    assert len(mtype["guidance"]["dangers"]) >= 3
    assert len(mtype["guidance"]["recommended_actions"]) >= 1

    mach_res = client.post(
        "/api/v1/machines",
        headers=headers,
        json={
            "machine_id": "PRON-001",
            "name": "Bearing Rig Alpha",
            "machine_type_id": mtype["id"],
            "plant_id": plant_id,
        },
    )
    assert mach_res.status_code == 201

    # Trigger critical prediction (horizon 9 hours -> LSS = 9 - 6 - 2 = 1 hr -> RED)
    pred_res = client.post(
        "/api/v1/machines/PRON-001/predict",
        headers=headers,
        json={
            "Product ID": "B-01",
            "Type": "H",
            "Air temperature [K]": 301.2,
            "Process temperature [K]": 311.5,
            "Rotational speed [rpm]": 1600,
            "Torque [Nm]": 65.0,
            "Tool wear [min]": 220,
            "ch_h_rms": 1.6,
            "ch_h_kurtosis": 5.2,
            "override_horizon_value": 9.0,
            "override_horizon_unit": "hours",
            "timestamp": 1700002000.0,
        },
    )
    assert pred_res.status_code == 200
    pred_data = pred_res.get_json()
    pred_id = pred_data["prediction_id"]

    # Verify plain-English alert and IN_APP-only notifications
    alerts = client.get("/api/v1/alerts", headers=headers).get_json()["items"]
    assert len(alerts) == 1
    assert alerts[0]["status"] == "ACTIVE"
    assert alerts[0]["title"]
    assert alerts[0]["plain_summary"]
    assert alerts[0]["recommended_action"]
    assert alerts[0]["machine_name"] == "Bearing Rig Alpha"

    notifs = client.get("/api/v1/notifications", headers=headers).get_json()["items"]
    assert len(notifs) >= 1
    assert all(n["channel"] == "IN_APP" for n in notifs)
    assert all(n["state"] == "DELIVERED" for n in notifs)

    # Verify Machine guidance includes dynamic sensor triggers & dangers
    m_detail = client.get("/api/v1/machines/PRON-001", headers=headers).get_json()["machine"]
    assert m_detail["guidance"]["urgency"] == "Immediate Maintenance Required"
    assert any("vibration" in a.lower() or "kurtosis" in a.lower() for a in m_detail["guidance"]["recommended_actions"])

    # Verify PDF report download
    pdf_res = client.get(f"/api/v1/machines/PRON-001/report/pdf?prediction_id={pred_id}", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.mimetype == "application/pdf"
    assert pdf_res.data.startswith(b"%PDF-")
    assert len(pdf_res.data) > 1000

    # Verify recovery to GREEN auto-resolves active alert without creating an ACTIVE GREEN alert
    rec_res = client.post(
        "/api/v1/machines/PRON-001/predict",
        headers=headers,
        json={
            "Product ID": "B-02",
            "Type": "H",
            "Air temperature [K]": 298.1,
            "Process temperature [K]": 308.6,
            "Rotational speed [rpm]": 1551,
            "Torque [Nm]": 42.8,
            "Tool wear [min]": 10,
            "override_horizon_value": 60.0,
            "override_horizon_unit": "hours",
            "timestamp": 1700003000.0,
        },
    )
    assert rec_res.status_code == 200
    alerts_after = client.get("/api/v1/alerts", headers=headers).get_json()["items"]
    assert len(alerts_after) == 1
    assert alerts_after[0]["status"] == "RESOLVED"

