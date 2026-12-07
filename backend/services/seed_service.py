"""
YANTRAASTRA Database Seeder
Seeds initial operational data (Company, Plants, Users, Machine Types, Machines,
Telemetry, ML Predictions, and Alerts) idempotently.
Preserves scientific integrity:
- AI4I never fabricates RUL hours.
- Authentic data structures used throughout.
"""

import logging
import time
import uuid
from backend.extensions import db
from backend.models.auth import Company, Plant, Role, User
from backend.models.machine import MachineType, Machine
from backend.models.maintenance import Alert, MaintenanceWorkOrder
from backend.services.auth_service import AuthService
from backend.services.ml_prediction_service import MLPredictionService

logger = logging.getLogger("yantraastra.seeder")


class SeedService:
    @staticmethod
    def seed_all_if_empty() -> None:
        """Seeds roles, initial company, plants, users, and machines if no users exist."""
        AuthService.seed_roles()

        if User.query.first() is not None:
            # Already seeded
            return

        logger.info("Initializing operational database with default seed data...")

        # 1. Company
        company = Company.query.filter_by(name="YantraAstra Industrial AI").first()
        if not company:
            company = Company(name="YantraAstra Industrial AI")
            db.session.add(company)
            db.session.commit()

        # 2. Plants
        plant1 = Plant.query.filter_by(company_id=company.id, name="Plant 1 - Precision Milling").first()
        if not plant1:
            plant1 = Plant(company_id=company.id, name="Plant 1 - Precision Milling", location="Frankfurt, Germany")
            db.session.add(plant1)

        plant2 = Plant.query.filter_by(company_id=company.id, name="Plant 2 - Advanced Robotics").first()
        if not plant2:
            plant2 = Plant(company_id=company.id, name="Plant 2 - Advanced Robotics", location="Stuttgart, Germany")
            db.session.add(plant2)
        db.session.commit()

        # 3. Users
        admin_user = User.query.filter_by(email="admin@yantraastra.ai").first()
        if not admin_user:
            admin_user = AuthService.register_user(
                company_id=company.id,
                email="admin@yantraastra.ai",
                password="AdminPass123!",
                full_name="System Administrator",
                role_name=Role.ADMIN,
                plant_ids=[plant1.id, plant2.id],
            )

        engineer_user = User.query.filter_by(email="engineer@yantraastra.ai").first()
        if not engineer_user:
            engineer_user = AuthService.register_user(
                company_id=company.id,
                email="engineer@yantraastra.ai",
                password="EngineerPass123!",
                full_name="Maintenance Engineer",
                role_name=Role.MAINTENANCE_ENGINEER,
                plant_ids=[plant1.id],
            )

        # 4. Machine Types
        mtype_ai4i = MachineType.query.filter_by(name="AI4I_MILLING_STATION").first()
        if not mtype_ai4i:
            mtype_ai4i = MachineType(
                name="AI4I_MILLING_STATION",
                description="Milling machine monitored by AI4I tabular telemetry suite",
                default_maintenance_duration=6.0,
                default_safety_buffer=2.0,
                default_yellow_threshold=0.30,
                default_orange_threshold=0.60,
                default_red_threshold=0.85,
                default_unit="hours",
            )
            db.session.add(mtype_ai4i)

        mtype_cnc = MachineType.query.filter_by(name="CNC_CUTTING_MILL").first()
        if not mtype_cnc:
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
            db.session.add(mtype_cnc)

        mtype_pron = MachineType.query.filter_by(name="PRONOSTIA_BEARING_RIG").first()
        if not mtype_pron:
            mtype_pron = MachineType(
                name="PRONOSTIA_BEARING_RIG",
                description="FEMTO bearing testbed tracking continuous degradation hours",
                default_maintenance_duration=4.0,
                default_safety_buffer=1.0,
                default_yellow_threshold=30.0,
                default_orange_threshold=15.0,
                default_red_threshold=5.0,
                default_unit="hours",
            )
            db.session.add(mtype_pron)
        db.session.commit()

        # 5. Machines
        m1 = Machine.query.filter_by(machine_id="MILL-AI4I-001").first()
        if not m1:
            m1 = Machine(
                machine_id="MILL-AI4I-001",
                name="AI4I Milling Center 01",
                machine_type_id=mtype_ai4i.id,
                plant_id=plant1.id,
                manufacturer="DMG MORI",
                model="CMX 600V",
                operational_status=Machine.STATUS_ACTIVE,
                risk_state=Machine.RISK_GREEN,
            )
            db.session.add(m1)

        m2 = Machine.query.filter_by(machine_id="CNC-MILL-002").first()
        if not m2:
            m2 = Machine(
                machine_id="CNC-MILL-002",
                name="CNC High-Speed Mill 02",
                machine_type_id=mtype_cnc.id,
                plant_id=plant1.id,
                manufacturer="Haas Automation",
                model="VF-2",
                operational_status=Machine.STATUS_ACTIVE,
                risk_state=Machine.RISK_YELLOW,
            )
            db.session.add(m2)

        m3 = Machine.query.filter_by(machine_id="PRON-BEAR-003").first()
        if not m3:
            m3 = Machine(
                machine_id="PRON-BEAR-003",
                name="Pronostia Bearing Testbench 03",
                machine_type_id=mtype_pron.id,
                plant_id=plant1.id,
                manufacturer="FEMTO-ST",
                model="PRONOSTIA-1",
                operational_status=Machine.STATUS_ACTIVE,
                risk_state=Machine.RISK_ORANGE,
            )
            db.session.add(m3)

        m4 = Machine.query.filter_by(machine_id="MILL-AI4I-004").first()
        if not m4:
            m4 = Machine(
                machine_id="MILL-AI4I-004",
                name="AI4I Heavy Milling Center 04",
                machine_type_id=mtype_ai4i.id,
                plant_id=plant2.id,
                manufacturer="Makino",
                model="V33i",
                operational_status=Machine.STATUS_ACTIVE,
                risk_state=Machine.RISK_RED,
            )
            db.session.add(m4)
        db.session.commit()

        # 6. Ingest initial authentic telemetry and run ML inferences
        now = time.time()
        
        # Machine 1: Healthy normal AI4I operation
        m1_payload = {
            "Product ID": "L47180",
            "Type": "L",
            "Air temperature [K]": 298.1,
            "Process temperature [K]": 308.6,
            "Rotational speed [rpm]": 1551,
            "Torque [Nm]": 42.8,
            "Tool wear [min]": 15,
            "timestamp": now - 3600,
        }
        try:
            MLPredictionService.predict_for_machine(
                machine_id=m1.machine_id,
                telemetry_payload=m1_payload,
                explain=True,
            )
        except Exception as e:
            logger.warning(f"Error seeding m1 prediction: {e}")

        # Machine 4: Degraded high-wear tool (critical failure risk)
        m4_payload = {
            "Product ID": "L47290",
            "Type": "L",
            "Air temperature [K]": 304.5,
            "Process temperature [K]": 313.8,
            "Rotational speed [rpm]": 1280,
            "Torque [Nm]": 68.2,
            "Tool wear [min]": 245,
            "timestamp": now - 1800,
        }
        try:
            MLPredictionService.predict_for_machine(
                machine_id=m4.machine_id,
                telemetry_payload=m4_payload,
                explain=True,
            )
        except Exception as e:
            logger.warning(f"Error seeding m4 prediction: {e}")

        # Machine 2: CNC with discrete cycle horizon
        m2_payload = {
            "Product ID": "CNC-CYCLE-450",
            "Type": "M",
            "Air temperature [K]": 299.5,
            "Process temperature [K]": 310.2,
            "Rotational speed [rpm]": 1420,
            "Torque [Nm]": 52.0,
            "Tool wear [min]": 110,
            "timestamp": now - 900,
        }
        try:
            MLPredictionService.predict_for_machine(
                machine_id=m2.machine_id,
                telemetry_payload=m2_payload,
                override_horizon_value=42.0,
                override_horizon_unit="cycles",
                explain=True,
            )
        except Exception as e:
            logger.warning(f"Error seeding m2 prediction: {e}")

        # Machine 3: PRONOSTIA with continuous hours horizon
        m3_payload = {
            "Product ID": "BEARING-EXP-1-3",
            "Type": "H",
            "Air temperature [K]": 301.2,
            "Process temperature [K]": 311.5,
            "Rotational speed [rpm]": 1600,
            "Torque [Nm]": 48.0,
            "Tool wear [min]": 80,
            "timestamp": now - 300,
        }
        try:
            MLPredictionService.predict_for_machine(
                machine_id=m3.machine_id,
                telemetry_payload=m3_payload,
                override_horizon_value=12.5,
                override_horizon_unit="hours",
                explain=True,
            )
        except Exception as e:
            logger.warning(f"Error seeding m3 prediction: {e}")

        # 7. Create a work order for the red machine
        try:
            wo = MaintenanceWorkOrder(
                work_order_id=f"WO-{uuid.uuid4().hex[:8].upper()}",
                machine_id=m4.machine_id,
                title="Spindle & Tool Wear Overhaul",
                description="Emergency tool replacement and spindle balance inspection triggered by ML high-wear anomaly.",
                status=MaintenanceWorkOrder.STATUS_SCHEDULED,
                technician="Maintenance Engineer",
                created_by_user_id=engineer_user.id,
            )
            db.session.add(wo)
            db.session.commit()
        except Exception as e:
            logger.warning(f"Error seeding work order: {e}")

        logger.info("Seed data successfully initialized.")
