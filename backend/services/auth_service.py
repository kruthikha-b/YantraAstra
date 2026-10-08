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
