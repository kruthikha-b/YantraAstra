"""
YANTRAASTRA Database Models Package
Aggregates all 16 database entities.
"""

from backend.models.auth import Company, Plant, Role, User, user_plants
from backend.models.machine import MachineType, Machine
from backend.models.telemetry import TelemetryRecord
from backend.models.ml import ModelVersion, Prediction, HorizonPrediction, PredictionExplanation
from backend.models.maintenance import (
    MaintenanceConfiguration,
    DeadlineRevision,
    Alert,
    MaintenanceWorkOrder,
)
from backend.models.notification import Notification

__all__ = [
    "Company",
    "Plant",
    "Role",
    "User",
    "user_plants",
    "MachineType",
    "Machine",
    "TelemetryRecord",
    "ModelVersion",
    "Prediction",
    "HorizonPrediction",
    "PredictionExplanation",
    "MaintenanceConfiguration",
    "DeadlineRevision",
    "Alert",
    "MaintenanceWorkOrder",
    "Notification",
]
