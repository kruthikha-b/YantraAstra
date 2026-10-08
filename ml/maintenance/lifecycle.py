"""
YANTRAASTRA Maintenance Work Order Lifecycle Management
Manages transitions: SCHEDULED -> IN_PROGRESS -> COMPLETED (plus CANCELLED, OVERDUE).
Tracks operational deadlines, execution durations, technicians, and work order audit logs.
"""

from typing import Dict, Any, List, Optional
from enum import Enum
import time
from dataclasses import dataclass, field, asdict


class WorkOrderStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    OVERDUE = "OVERDUE"


@dataclass
class MaintenanceWorkOrder:
    work_order_id: str
    machine_id: str
    predicted_deadline: float
    deadline_unit: str  # 'hours' or 'cycles'
    status: WorkOrderStatus
    created_at: float
    scheduled_start: Optional[float] = None
    actual_start: Optional[float] = None
    actual_completion: Optional[float] = None
    actual_duration: Optional[float] = None
    technician: Optional[str] = None
    notes: Optional[str] = None
    post_maintenance_inspected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value
        return d


class MaintenanceLifecycleManager:
    """
    Manages operational work orders and tracks maintenance task lifecycle.
    """

    def __init__(self):
        self._work_orders: Dict[str, MaintenanceWorkOrder] = {}
        self._order_counter = 0

    def create_work_order(
        self,
        machine_id: str,
        predicted_deadline: float,
        deadline_unit: str,
        scheduled_start: Optional[float] = None,
        technician: Optional[str] = None,
        notes: Optional[str] = None,
        timestamp: Optional[float] = None,
    ) -> MaintenanceWorkOrder:
        self._order_counter += 1
        ts = timestamp if timestamp is not None else time.time()
        wo_id = f"WO-{machine_id}-{self._order_counter:05d}"

        wo = MaintenanceWorkOrder(
            work_order_id=wo_id,
            machine_id=machine_id,
            predicted_deadline=predicted_deadline,
            deadline_unit=deadline_unit,
            status=WorkOrderStatus.SCHEDULED,
            created_at=ts,
            scheduled_start=scheduled_start,
            technician=technician,
            notes=notes,
        )
        self._work_orders[wo_id] = wo
        return wo

    def start_work_order(
        self,
        work_order_id: str,
        actual_start: Optional[float] = None,
        technician: Optional[str] = None,
    ) -> MaintenanceWorkOrder:
        wo = self._get_order(work_order_id)
        if wo.status in {WorkOrderStatus.COMPLETED, WorkOrderStatus.CANCELLED}:
            raise ValueError(f"Cannot start work order in state {wo.status.value}")

        wo.status = WorkOrderStatus.IN_PROGRESS
        wo.actual_start = actual_start if actual_start is not None else time.time()
        if technician:
            wo.technician = technician
        return wo

    def complete_work_order(
        self,
        work_order_id: str,
        actual_completion: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> MaintenanceWorkOrder:
        wo = self._get_order(work_order_id)
        if wo.status != WorkOrderStatus.IN_PROGRESS:
            raise ValueError(f"Cannot complete work order that is not IN_PROGRESS (current: {wo.status.value})")

        comp_ts = actual_completion if actual_completion is not None else time.time()
        wo.status = WorkOrderStatus.COMPLETED
        wo.actual_completion = comp_ts
        if wo.actual_start is not None:
            wo.actual_duration = round(comp_ts - wo.actual_start, 4)
        if notes:
            wo.notes = f"{wo.notes or ''} | Completion note: {notes}".strip(" |")
        return wo

    def cancel_work_order(self, work_order_id: str, reason: str) -> MaintenanceWorkOrder:
        wo = self._get_order(work_order_id)
        wo.status = WorkOrderStatus.CANCELLED
        wo.notes = f"{wo.notes or ''} | Cancel reason: {reason}".strip(" |")
        return wo

    def get_active_orders_for_machine(self, machine_id: str) -> List[MaintenanceWorkOrder]:
        return [
            wo for wo in self._work_orders.values()
            if wo.machine_id == machine_id and wo.status in {WorkOrderStatus.SCHEDULED, WorkOrderStatus.IN_PROGRESS}
        ]

    def get_completed_orders_for_machine(self, machine_id: str) -> List[MaintenanceWorkOrder]:
        return [
            wo for wo in self._work_orders.values()
            if wo.machine_id == machine_id and wo.status == WorkOrderStatus.COMPLETED
        ]

    def _get_order(self, work_order_id: str) -> MaintenanceWorkOrder:
        if work_order_id not in self._work_orders:
            raise KeyError(f"Work order {work_order_id} not found.")
        return self._work_orders[work_order_id]
