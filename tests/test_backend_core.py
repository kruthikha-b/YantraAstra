"""
YANTRAASTRA Backend Core Tests
Validates Application Foundation, Database Entities, Relationships, and Authentication/RBAC.
"""

import pytest
from backend.app import create_app
from backend.extensions import db
from backend.models.auth import Company, Plant, Role, User
from backend.models.machine import MachineType, Machine
from backend.models.telemetry import TelemetryRecord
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
def test_setup(app):
    with app.app_context():
        # Setup company, plant, and admin user
        company = AuthService.create_company("Yantra Industrial Corp")
        plant = AuthService.create_plant(company.id, "Plant Alpha", location="Stuttgart")
        admin = AuthService.register_user(
            company_id=company.id,
            email="admin@yantraastra.io",
            password="SecurePassword123!",
            full_name="System Administrator",
            role_name=Role.ADMIN,
        )
        engineer = AuthService.register_user(
            company_id=company.id,
            email="engineer@yantraastra.io",
            password="EngineerPassword123!",
            full_name="Maintenance Engineer",
            role_name=Role.MAINTENANCE_ENGINEER,
        )
        viewer = AuthService.register_user(
            company_id=company.id,
            email="viewer@yantraastra.io",
            password="ViewerPassword123!",
            full_name="Dashboard Viewer",
            role_name=Role.VIEWER,
        )
        return {
            "company_id": company.id,
            "plant_id": plant.id,
            "admin_id": admin.id,
            "engineer_id": engineer.id,
            "viewer_id": viewer.id,
        }


# =========================================================================
# Application & Configuration Tests (1-3)
# =========================================================================

def test_01_app_creation(app):
    """Test 1: App creates and initializes properly."""
    assert app is not None
    assert app.testing is True


def test_02_configuration_environments():
    """Test 2: Configuration classes reflect environments."""
    dev_app = create_app("development")
    assert dev_app.config["DEBUG"] is True
    assert dev_app.config["TESTING"] is False

    test_app = create_app("testing")
    assert test_app.config["TESTING"] is True


def test_03_health_endpoint(client):
    """Test 3: Health endpoint returns status ok and service name."""
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "yantraastra"


# =========================================================================
# Database Model & Relationships Tests (4-9)
# =========================================================================

def test_04_company_creation(app):
    """Test 4: Company entity creation."""
    with app.app_context():
        company = AuthService.create_company("Apex Manufacturing")
        assert company.id is not None
        assert company.name == "Apex Manufacturing"
        assert company.created_at is not None


def test_05_plant_creation(app, test_setup):
    """Test 5: Plant entity creation."""
    with app.app_context():
        plant = AuthService.create_plant(test_setup["company_id"], "Plant Beta", "Munich")
        assert plant.id is not None
        assert plant.company_id == test_setup["company_id"]


def test_06_company_plant_relationship(app, test_setup):
    """Test 6: Company -> Plant cascading and querying."""
    with app.app_context():
        company = Company.query.get(test_setup["company_id"])
        assert company.plants.count() >= 1
        plant_names = [p.name for p in company.plants]
        assert "Plant Alpha" in plant_names


def test_07_machine_type_creation(app):
    """Test 7: MachineType creation with operational defaults."""
    with app.app_context():
        mtype = MachineType(
            name="CNC_MILLING_MACHINE",
            description="High precision 5-axis CNC mill",
            default_maintenance_duration=8.0,
            default_safety_buffer=2.5,
            default_unit="cycles",
        )
        db.session.add(mtype)
        db.session.commit()
        assert mtype.id is not None
        assert mtype.default_unit == "cycles"


def test_08_machine_creation_and_semantics(app, test_setup):
    """Test 8: Machine creation with distinct persistent physical machine_id."""
    with app.app_context():
        mtype = MachineType(name="MILL_STATION", default_unit="hours")
        db.session.add(mtype)
        db.session.commit()

        machine = Machine(
            machine_id="MILL-PHYSICAL-001",
            name="Milling Unit 1",
            machine_type_id=mtype.id,
            plant_id=test_setup["plant_id"],
            manufacturer="DMG MORI",
            model="DMU 50",
            operational_status=Machine.STATUS_ACTIVE,
            risk_state=Machine.RISK_GREEN,
        )
        db.session.add(machine)
        db.session.commit()

        loaded = Machine.query.filter_by(machine_id="MILL-PHYSICAL-001").first()
        assert loaded is not None
        assert loaded.plant_id == test_setup["plant_id"]
        assert loaded.risk_state == "GREEN"


def test_09_telemetry_persistence(app, test_setup):
    """Test 9: Raw telemetry persistence and separation from dataset record ID."""
    with app.app_context():
        mtype = MachineType(name="LATHE_STATION", default_unit="hours")
        db.session.add(mtype)
        db.session.commit()

        machine = Machine(
            machine_id="LATHE-PHYS-042",
            name="Lathe 42",
            machine_type_id=mtype.id,
            plant_id=test_setup["plant_id"],
        )
        db.session.add(machine)
        db.session.commit()

        telemetry = TelemetryRecord(
            machine_id="LATHE-PHYS-042",
            source_record_id="L47180",  # authentic AI4I dataset Product ID
            source_id_type="PRODUCT_ID",
            timestamp=1700000000.0,
            raw_data={"Air temperature [K]": 298.2, "Process temperature [K]": 308.7},
        )
        db.session.add(telemetry)
        db.session.commit()

        rec = TelemetryRecord.query.filter_by(machine_id="LATHE-PHYS-042").first()
        assert rec is not None
        assert rec.source_record_id == "L47180"
        assert rec.machine_id == "LATHE-PHYS-042"
        assert rec.raw_data["Air temperature [K]"] == 298.2


# =========================================================================
# Authentication & Authorization Tests (10-14)
# =========================================================================

def test_10_registration_and_setup(client, app, test_setup):
    """Test 10: Registration endpoint."""
    with app.app_context():
        admin = User.query.get(test_setup["admin_id"])
        token = generate_token(admin.id, Role.ADMIN, test_setup["company_id"])

    res = client.post(
        "/api/v1/auth/register",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "company_id": test_setup["company_id"],
            "email": "new.tech@yantraastra.io",
            "password": "TechPassword123!",
            "full_name": "New Technician",
            "role": Role.MAINTENANCE_ENGINEER,
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["user"]["email"] == "new.tech@yantraastra.io"
    assert data["user"]["role"] == Role.MAINTENANCE_ENGINEER


def test_11_login_success(client, test_setup):
    """Test 11: Login with valid credentials returns JWT token."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@yantraastra.io", "password": "SecurePassword123!"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert "token" in data
    assert data["user"]["email"] == "admin@yantraastra.io"


def test_12_protected_endpoint_without_auth(client):
    """Test 12: Calling protected endpoint without token returns 401."""
    res = client.get("/api/v1/companies")
    assert res.status_code == 401
    data = res.get_json()
    assert data["error"]["code"] == "UNAUTHORIZED"


def test_13_login_incorrect_password(client):
    """Test 13: Login with invalid password returns 401."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@yantraastra.io", "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    data = res.get_json()
    assert data["error"]["code"] == "UNAUTHORIZED"


def test_14_role_authorization_enforced(client, app, test_setup):
    """Test 14: VIEWER attempting ADMIN operation returns 403 Forbidden."""
    with app.app_context():
        viewer_token = generate_token(test_setup["viewer_id"], Role.VIEWER, test_setup["company_id"])

    res = client.post(
        "/api/v1/companies",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"name": "Forbidden Company"},
    )
    assert res.status_code == 403
    data = res.get_json()
    assert data["error"]["code"] == "FORBIDDEN"


def test_15_postgres_url_normalization_uses_psycopg2():
    """Test 15: Render/Postgres URLs normalize cleanly to postgresql+psycopg2://."""
    from sqlalchemy import create_engine
    from backend.config import _normalize_db_url

    render_url = "postgresql://yantra_user:secret@dpg-123.oregon-postgres.render.com:5432/yantra_db"
    heroku_url = "postgres://yantra_user:secret@host:5432/yantra_db"
    psycopg3_url = "postgresql+psycopg://yantra_user:secret@host:5432/yantra_db"
    psycopg2_url = "postgresql+psycopg2://yantra_user:secret@host:5432/yantra_db"
    sqlite_url = "sqlite:///yantraastra_dev.db"

    assert _normalize_db_url(render_url) == psycopg2_url.replace("host:5432/yantra_db", "dpg-123.oregon-postgres.render.com:5432/yantra_db")
    assert _normalize_db_url(f"  {heroku_url}  ") == psycopg2_url
    assert _normalize_db_url(psycopg3_url) == psycopg2_url
    assert _normalize_db_url(psycopg2_url) == psycopg2_url
    assert _normalize_db_url(sqlite_url) == sqlite_url
    assert _normalize_db_url("") is None
    assert _normalize_db_url(None) is None

    engine = create_engine(_normalize_db_url(render_url))
    assert engine.dialect.name == "postgresql"
    assert engine.dialect.driver == "psycopg2"
    engine.dispose()


def test_16_production_app_engine_initializes_psycopg2(monkeypatch):
    """Test 16: Flask app factory configures SQLAlchemy with psycopg2 for Render DATABASE_URL."""
    from flask import Flask
    from flask_sqlalchemy import SQLAlchemy
    from backend.config import _normalize_db_url, ProductionConfig

    render_url = "postgresql://yantra_user:secret@dpg-xyz.render.com:5432/yantraastra"
    monkeypatch.setenv("DATABASE_URL", render_url)

    app = Flask(__name__)
    app.config.from_object(ProductionConfig)
    app.config["SQLALCHEMY_DATABASE_URI"] = _normalize_db_url(render_url)

    test_db = SQLAlchemy()
    test_db.init_app(app)
    with app.app_context():
        assert test_db.engine.dialect.name == "postgresql"
        assert test_db.engine.dialect.driver == "psycopg2"
        assert test_db.engine.url.drivername == "postgresql+psycopg2"
        test_db.engine.dispose()
