"""
YANTRAASTRA Maintenance Work Order Service
Integrates ml.maintenance.lifecycle WorkOrderStatus.
Manages work order execution: SCHEDULED -> IN_PROGRESS -> COMPLETED / CANCELLED / OVERDUE.
Strict rule: Does NOT artificially reset machine risk to zero/GREEN upon completion.
Risk update must come genuinely from subsequent telemetry inference.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid
from backend.extensions import db
from backend.models.maintenance import MaintenanceWorkOrder
from backend.models.machine import Machine
from backend.errors.handlers import BadRequestError, NotFoundError, ConflictError
from ml.maintenance.lifecycle import WorkOrderStatus


class MaintenanceWorkOrderService:
    @staticmethod
    def create_work_order(
        machine_id: str,
        title: str,
        description: Optional[str] = None,
        predicted_deadline: Optional[float] = None,
        deadline_unit: Optional[str] = None,
        scheduled_start: Optional[datetime] = None,
        technician: Optional[str] = None,
        notes: Optional[str] = None,
        created_by_user_id: Optional[int] = None,
    ) -> MaintenanceWorkOrder:
        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if not machine:
            raise NotFoundError(f"Machine '{machine_id}' not found.")

        if not title or not title.strip():
            raise BadRequestError("Work order title is required.")

        wo_code = f"WO-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        work_order = MaintenanceWorkOrder(
            work_order_id=wo_code,
            machine_id=machine.machine_id,
            title=title.strip(),
            description=description,
            predicted_deadline=predicted_deadline,
            deadline_unit=deadline_unit,
            status=WorkOrderStatus.SCHEDULED.value,
            scheduled_start=scheduled_start,
            technician=technician,
            notes=notes,
            created_by_user_id=created_by_user_id,
        )
        db.session.add(work_order)
        db.session.commit()
        return work_order

    @staticmethod
    def get_work_order(work_order_id: str) -> MaintenanceWorkOrder:
        """Looks up by work_order_id string (e.g. WO-20261008-ABC) or numeric id."""
        if work_order_id.isdigit():
            wo = db.session.get(MaintenanceWorkOrder, int(work_order_id))
        else:
            wo = MaintenanceWorkOrder.query.filter_by(work_order_id=work_order_id).first()
        if not wo:
            raise NotFoundError(f"Work order '{work_order_id}' not found.")
        return wo

    @staticmethod
    def get_work_orders_query(
        machine_id: Optional[str] = None,
        status: Optional[str] = None,
        company_id: Optional[int] = None,
    ):
        from backend.models.auth import Plant
        query = MaintenanceWorkOrder.query
        if company_id is not None:
            query = query.join(Machine, MaintenanceWorkOrder.machine_id == Machine.machine_id).join(Plant, Machine.plant_id == Plant.id).filter(Plant.company_id == company_id)
        if machine_id:
            query = query.filter(MaintenanceWorkOrder.machine_id == machine_id)
        if status:
            query = query.filter(MaintenanceWorkOrder.status == status)
        return query.order_by(MaintenanceWorkOrder.created_at.desc())

    @staticmethod
    def update_work_order(
        work_order_id: str,
        update_data: Dict[str, Any],
    ) -> MaintenanceWorkOrder:
        wo = MaintenanceWorkOrderService.get_work_order(work_order_id)
        valid_statuses = [s.value for s in WorkOrderStatus]

        if "status" in update_data:
            new_status = update_data["status"]
            if new_status not in valid_statuses:
                raise BadRequestError(f"Invalid status '{new_status}'. Allowed: {valid_statuses}")
            
            # Transition lifecycle rules
            if new_status == WorkOrderStatus.IN_PROGRESS.value and not wo.actual_start:
                wo.actual_start = datetime.utcnow()
            elif new_status == WorkOrderStatus.COMPLETED.value:
                if not wo.actual_completion:
                    wo.actual_completion = datetime.utcnow()
                if wo.actual_start and wo.actual_completion and not wo.actual_duration:
                    duration_hours = (wo.actual_completion - wo.actual_start).total_seconds() / 3600.0
                    wo.actual_duration = round(duration_hours, 2)
                # CRITICAL RULE: Do NOT artificially reset machine risk to zero or GREEN!
                # Subsequent telemetry will genuinely update the risk state.

            wo.status = new_status

        if "technician" in update_data:
            wo.technician = update_data["technician"]
        if "notes" in update_data:
            wo.notes = update_data["notes"]
        if "title" in update_data:
            wo.title = update_data["title"]
        if "description" in update_data:
            wo.description = update_data["description"]
        if "actual_duration" in update_data:
            wo.actual_duration = float(update_data["actual_duration"])

        wo.updated_at = datetime.utcnow()
        db.session.commit()
        return wo
