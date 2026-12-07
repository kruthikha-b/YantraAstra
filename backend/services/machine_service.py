"""
YANTRAASTRA Machine and MachineType Management Service
Manages physical machine assets and types with strict semantic separation:
machine_id is the persistent physical asset identifier.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.machine import MachineType, Machine
from backend.models.auth import Plant
from backend.errors.handlers import BadRequestError, NotFoundError, ConflictError


class MachineService:
    @staticmethod
    def create_machine_type(
        name: str,
        description: Optional[str] = None,
        schema_config: Optional[Dict[str, Any]] = None,
        default_maintenance_duration: float = 6.0,
        default_safety_buffer: float = 2.0,
        default_yellow_threshold: float = 24.0,
        default_orange_threshold: float = 12.0,
        default_red_threshold: float = 4.0,
        default_unit: str = "hours",
    ) -> MachineType:
        if not name or not name.strip():
            raise BadRequestError("Machine type name is required.")
        name = name.strip()
        if MachineType.query.filter_by(name=name).first():
            raise ConflictError(f"Machine type '{name}' already exists.")
        if default_unit not in ("hours", "cycles"):
            raise BadRequestError("default_unit must be 'hours' or 'cycles'.")

        mtype = MachineType(
            name=name,
            description=description,
            schema_config=schema_config,
            default_maintenance_duration=default_maintenance_duration,
            default_safety_buffer=default_safety_buffer,
            default_yellow_threshold=default_yellow_threshold,
            default_orange_threshold=default_orange_threshold,
            default_red_threshold=default_red_threshold,
            default_unit=default_unit,
        )
        db.session.add(mtype)
        db.session.commit()
        return mtype

    @staticmethod
    def get_machine_types() -> List[MachineType]:
        return MachineType.query.all()

    @staticmethod
    def get_machine_type(type_id: int) -> MachineType:
        mtype = db.session.get(MachineType, type_id)
        if not mtype:
            raise NotFoundError(f"Machine type with ID {type_id} not found.")
        return mtype

    @staticmethod
    def create_machine(
        machine_id: str,
        name: str,
        machine_type_id: int,
        plant_id: int,
        manufacturer: Optional[str] = None,
        model: Optional[str] = None,
        installation_date: Optional[datetime] = None,
        operational_status: str = Machine.STATUS_ACTIVE,
    ) -> Machine:
        if not machine_id or not machine_id.strip():
            raise BadRequestError("machine_id (persistent physical identifier) is required.")
        machine_id = machine_id.strip()

        # Semantic verification: AI4I product identifiers must not be passed as machine_id
        if Machine.query.filter_by(machine_id=machine_id).first():
            raise ConflictError(f"Machine with identifier '{machine_id}' already exists.")

        if not name or not name.strip():
            raise BadRequestError("Machine name is required.")

        MachineService.get_machine_type(machine_type_id)
        plant = db.session.get(Plant, plant_id)
        if not plant:
            raise NotFoundError(f"Plant with ID {plant_id} not found.")

        machine = Machine(
            machine_id=machine_id,
            name=name.strip(),
            machine_type_id=machine_type_id,
            plant_id=plant_id,
            manufacturer=manufacturer,
            model=model,
            installation_date=installation_date,
            operational_status=operational_status,
            risk_state=Machine.RISK_GREEN,
        )
        db.session.add(machine)
        db.session.commit()

        return machine

    @staticmethod
    def get_machine_by_id(machine_id: str, company_id: Optional[int] = None) -> Machine:
        """Looks up a machine by its persistent physical identifier string, scoped to company if specified."""
        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if not machine:
            raise NotFoundError(f"Machine '{machine_id}' not found.")
        if company_id is not None and machine.plant and machine.plant.company_id != company_id:
            raise NotFoundError(f"Machine '{machine_id}' not found.")
        return machine

    @staticmethod
    def get_machines_query(
        plant_id: Optional[int] = None,
        machine_type_id: Optional[int] = None,
        operational_status: Optional[str] = None,
        risk_state: Optional[str] = None,
        company_id: Optional[int] = None,
    ):
        """Constructs a query for machines with tenant filtering."""
        query = Machine.query
        if company_id is not None:
            query = query.join(Plant, Machine.plant_id == Plant.id).filter(Plant.company_id == company_id)
        if plant_id is not None:
            query = query.filter(Machine.plant_id == plant_id)
        if machine_type_id is not None:
            query = query.filter(Machine.machine_type_id == machine_type_id)
        if operational_status:
            query = query.filter(Machine.operational_status == operational_status)
        if risk_state:
            query = query.filter(Machine.risk_state == risk_state)
        return query.order_by(Machine.created_at.desc())

    @staticmethod
    def update_machine(machine_id: str, update_data: Dict[str, Any]) -> Machine:
        machine = MachineService.get_machine_by_id(machine_id)

        if "name" in update_data:
            name = update_data["name"]
            if not name or not str(name).strip():
                raise BadRequestError("Machine name cannot be empty.")
            machine.name = str(name).strip()

        if "machine_type_id" in update_data:
            MachineService.get_machine_type(update_data["machine_type_id"])
            machine.machine_type_id = update_data["machine_type_id"]

        if "plant_id" in update_data:
            plant = db.session.get(Plant, update_data["plant_id"])
            if not plant:
                raise NotFoundError(f"Plant with ID {update_data['plant_id']} not found.")
            machine.plant_id = update_data["plant_id"]

        if "manufacturer" in update_data:
            machine.manufacturer = update_data["manufacturer"]
        if "model" in update_data:
            machine.model = update_data["model"]
        if "operational_status" in update_data:
            machine.operational_status = update_data["operational_status"]
        if "risk_state" in update_data:
            machine.risk_state = update_data["risk_state"]

        machine.updated_at = datetime.utcnow()
        db.session.commit()
        return machine

    @staticmethod
    def delete_machine(machine_id: str) -> None:
        machine = MachineService.get_machine_by_id(machine_id)
        db.session.delete(machine)
        db.session.commit()
