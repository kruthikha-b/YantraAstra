"""
YANTRAASTRA Authentication and Organization Service
Handles company, plant, role, and user management and authentication.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.auth import Company, Plant, Role, User
from backend.utils.auth import generate_token
from backend.errors.handlers import (
    BadRequestError,
    UnauthorizedError,
    ConflictError,
    NotFoundError,
)


class AuthService:
    @staticmethod
    def seed_roles() -> None:
        """Seeds default operational roles if they do not exist."""
        default_roles = [
            (Role.ADMIN, "Full administrative access across companies, plants, and machines."),
            (Role.PLANT_MANAGER, "Operational management of plant machines, telemetry, and alerts."),
            (Role.MAINTENANCE_ENGINEER, "Technical execution of work orders, machine inspection, and alerts."),
            (Role.VIEWER, "Read-only access to operational dashboards and machine telemetry."),
        ]
        for role_name, desc in default_roles:
            if not Role.query.filter_by(name=role_name).first():
                r = Role(name=role_name, description=desc)
                db.session.add(r)
        db.session.commit()

    @staticmethod
    def create_company(name: str) -> Company:
        if not name or not name.strip():
            raise BadRequestError("Company name is required.")
        name = name.strip()
        if Company.query.filter_by(name=name).first():
            raise ConflictError(f"Company with name '{name}' already exists.")
        company = Company(name=name)
        db.session.add(company)
        db.session.commit()
        return company

    @staticmethod
    def get_company(company_id: int) -> Company:
        company = db.session.get(Company, company_id)
        if not company:
            raise NotFoundError(f"Company with ID {company_id} not found.")
        return company

    @staticmethod
    def update_company(company_id: int, name: str) -> Company:
        company = AuthService.get_company(company_id)
        if not name or not name.strip():
            raise BadRequestError("Company name cannot be empty.")
        name = name.strip()
        existing = Company.query.filter_by(name=name).first()
        if existing and existing.id != company_id:
            raise ConflictError(f"Company name '{name}' is already in use.")
        company.name = name
        company.updated_at = datetime.utcnow()
        db.session.commit()
        return company

    @staticmethod
    def create_plant(company_id: int, name: str, location: Optional[str] = None) -> Plant:
        if not name or not name.strip():
            raise BadRequestError("Plant name is required.")
        AuthService.get_company(company_id)
        name = name.strip()
        if Plant.query.filter_by(company_id=company_id, name=name).first():
            raise ConflictError(f"Plant '{name}' already exists in company {company_id}.")
        plant = Plant(company_id=company_id, name=name, location=location)
        db.session.add(plant)
        db.session.commit()
        return plant

    @staticmethod
    def get_plant(plant_id: int) -> Plant:
        plant = db.session.get(Plant, plant_id)
        if not plant:
            raise NotFoundError(f"Plant with ID {plant_id} not found.")
        return plant

    @staticmethod
    def update_plant(plant_id: int, name: Optional[str] = None, location: Optional[str] = None) -> Plant:
        plant = AuthService.get_plant(plant_id)
        if name is not None:
            name = name.strip()
            if not name:
                raise BadRequestError("Plant name cannot be empty.")
            existing = Plant.query.filter_by(company_id=plant.company_id, name=name).first()
            if existing and existing.id != plant_id:
                raise ConflictError(f"Plant name '{name}' already exists in this company.")
            plant.name = name
        if location is not None:
            plant.location = location.strip()
        plant.updated_at = datetime.utcnow()
        db.session.commit()
        return plant

    @staticmethod
    def get_company_plants(company_id: int) -> List[Plant]:
        AuthService.get_company(company_id)
        return Plant.query.filter_by(company_id=company_id).all()

    @staticmethod
    def register_user(
        company_id: int,
        email: str,
        password: str,
        full_name: str,
        role_name: str,
        plant_ids: Optional[List[int]] = None,
    ) -> User:
        if not email or "@" not in email:
            raise BadRequestError("Valid email is required.")
        if not password or len(password) < 6:
            raise BadRequestError("Password must be at least 6 characters.")
        if not full_name or not full_name.strip():
            raise BadRequestError("Full name is required.")
            
        AuthService.get_company(company_id)
        email = email.lower().strip()
        if User.query.filter_by(email=email).first():
            raise ConflictError(f"User with email '{email}' already exists.")

        role = Role.query.filter_by(name=role_name).first()
        if not role:
            raise BadRequestError(f"Invalid role '{role_name}'. Available: {Role.ROLES}")

        user = User(
            company_id=company_id,
            role_id=role.id,
            email=email,
            full_name=full_name.strip(),
        )
        user.set_password(password)

        if plant_ids:
            plants = Plant.query.filter(Plant.id.in_(plant_ids), Plant.company_id == company_id).all()
            user.assigned_plants = plants

        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def register_company_account(
        company_name: str,
        email: str,
        password: str,
        full_name: str,
        plant_name: Optional[str] = None,
        seed_starter_data: bool = False,
    ) -> Dict[str, Any]:
        from backend.models.machine import MachineType, Machine

        if not email or "@" not in email:
            raise BadRequestError("Valid email is required.")
        if not password or len(password) < 6:
            raise BadRequestError("Password must be at least 6 characters.")
        if not full_name or not full_name.strip():
            raise BadRequestError("Full name is required.")

        email = email.lower().strip()
        if User.query.filter_by(email=email).first():
            raise ConflictError(f"User with email '{email}' already exists.")

        c_name = company_name.strip() if company_name and company_name.strip() else f"{full_name.strip()}'s Enterprise"
        if Company.query.filter_by(name=c_name).first():
            raise ConflictError(f"Organization '{c_name}' already exists. Please use a unique organization name.")

        company = Company(name=c_name)
        db.session.add(company)
        db.session.flush()

        # Only create an initial plant if explicitly named by user or when starter data is requested
        plant = None
        if (plant_name and plant_name.strip()) or seed_starter_data:
            p_name = plant_name.strip() if plant_name and plant_name.strip() else "Primary Production Facility"
            plant = Plant(company_id=company.id, name=p_name, location="Industrial Hub")
            db.session.add(plant)
            db.session.flush()

        admin_role = Role.query.filter_by(name=Role.ADMIN).first()
        if not admin_role:
            AuthService.seed_roles()
            admin_role = Role.query.filter_by(name=Role.ADMIN).first()

        user = User(
            company_id=company.id,
            role_id=admin_role.id,
            email=email,
            full_name=full_name.strip(),
        )
        user.set_password(password)
        if plant is not None:
            user.assigned_plants = [plant]
        db.session.add(user)
        db.session.flush()

        # Seed starter assets only if explicitly opted in
        if seed_starter_data and plant is not None:
            # Ensure standard machine types exist
            pron_type = MachineType.query.filter(MachineType.name.like("%PRON%") | MachineType.name.like("%Bearing%")).first()
            if not pron_type:
                pron_type = MachineType(name="PRONOSTIA_BEARING_RIG", default_unit="hours", default_maintenance_duration=4.0, default_safety_buffer=1.0)
                db.session.add(pron_type)
                db.session.flush()

            cnc_type = MachineType.query.filter(MachineType.name.like("%CNC%")).first()
            if not cnc_type:
                cnc_type = MachineType(name="CNC_CUTTING_MILL", default_unit="cycles", default_maintenance_duration=15.0, default_safety_buffer=5.0)
                db.session.add(cnc_type)
                db.session.flush()

            ai4i_type = MachineType.query.filter(MachineType.name.like("%AI4I%") | MachineType.name.like("%Milling%")).first()
            if not ai4i_type:
                ai4i_type = MachineType(name="AI4I_MILLING_STATION", default_unit="hours", default_maintenance_duration=6.0, default_safety_buffer=2.0)
                db.session.add(ai4i_type)
                db.session.flush()

            starter_configs = [
                (f"PRON-BEAR-C{company.id}01", "High-Speed Bearing Testbed", pron_type.id, "Pronostia Experimental", "B-200"),
                (f"CNC-MILL-C{company.id}01", "5-Axis CNC Precision Mill", cnc_type.id, "Haas Automation", "VF-2TR"),
                (f"MILL-AI4I-C{company.id}01", "High-Throughput Milling Station", ai4i_type.id, "DMG MORI", "CMX-600"),
            ]

            for mid, mname, mtype_id, mfr, mdl in starter_configs:
                if not Machine.query.filter_by(machine_id=mid).first():
                    m = Machine(
                        machine_id=mid,
                        name=mname,
                        machine_type_id=mtype_id,
                        plant_id=plant.id,
                        manufacturer=mfr,
                        model=mdl,
                        operational_status=Machine.STATUS_ACTIVE,
                        risk_state=Machine.RISK_GREEN,
                    )
                    db.session.add(m)

        db.session.commit()
        token = generate_token(user_id=user.id, role=admin_role.name, company_id=company.id)
        return {
            "token": token,
            "user": user.to_dict(),
            "company": company.to_dict(),
            "plant": plant.to_dict() if plant else None,
            "message": "Organization account created successfully.",
        }

    @staticmethod
    def authenticate(email: str, password: str) -> Dict[str, Any]:
        if not email or not password:
            raise BadRequestError("Email and password are required.")
        email = email.lower().strip()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            raise UnauthorizedError("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedError("User account is inactive.")

        token = generate_token(
            user_id=user.id,
            role=user.role.name,
            company_id=user.company_id,
        )
        return {
            "token": token,
            "user": user.to_dict(),
        }
