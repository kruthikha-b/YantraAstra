"""
YANTRAASTRA Hierarchical Maintenance Configuration Service
Resolves configuration precedence:
Machine Override -> Machine Type -> Plant Default -> Company Default -> ML Engine Default.
Consumes ml.maintenance.config.AssetMaintenanceConfig directly.
"""

from typing import Dict, Any, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.maintenance import MaintenanceConfiguration
from backend.models.machine import Machine, MachineType
from backend.models.auth import Plant, Company
from ml.maintenance.config import AssetMaintenanceConfig, ConfigManager
from backend.errors.handlers import BadRequestError, NotFoundError


class MaintenanceConfigService:
    @staticmethod
    def get_or_create_config(
        entity_type: str,
        entity_id: str,
        unit: str,
        maintenance_duration: float,
        safety_buffer: float,
        yellow_threshold: float,
        orange_threshold: float,
        red_threshold: float,
        risk_threshold_override: float = 0.70,
        cooldown_seconds: float = 3600.0,
    ) -> MaintenanceConfiguration:
        if unit not in ("hours", "cycles"):
            raise BadRequestError("Unit must be 'hours' or 'cycles'.")
        if not (red_threshold <= orange_threshold <= yellow_threshold):
            raise BadRequestError("Threshold precedence error: expected red <= orange <= yellow.")

        cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=entity_type, entity_id=str(entity_id), unit=unit
        ).first()

        if cfg:
            cfg.maintenance_duration = maintenance_duration
            cfg.safety_buffer = safety_buffer
            cfg.yellow_threshold = yellow_threshold
            cfg.orange_threshold = orange_threshold
            cfg.red_threshold = red_threshold
            cfg.risk_threshold_override = risk_threshold_override
            cfg.cooldown_seconds = cooldown_seconds
            cfg.updated_at = datetime.utcnow()
        else:
            cfg = MaintenanceConfiguration(
                entity_type=entity_type,
                entity_id=str(entity_id),
                unit=unit,
                maintenance_duration=maintenance_duration,
                safety_buffer=safety_buffer,
                yellow_threshold=yellow_threshold,
                orange_threshold=orange_threshold,
                red_threshold=red_threshold,
                risk_threshold_override=risk_threshold_override,
                cooldown_seconds=cooldown_seconds,
            )
            db.session.add(cfg)

        db.session.commit()
        return cfg

    @staticmethod
    def resolve_effective_config(
        machine_id: str,
        unit: str,
    ) -> AssetMaintenanceConfig:
        """
        Resolves effective configuration following strict hierarchy:
        1. Machine Override
        2. Machine Type Configuration
        3. Plant Configuration
        4. Company Configuration
        5. Machine Type Default columns
        6. System/ML Default (ConfigManager)
        """
        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if not machine:
            raise NotFoundError(f"Machine '{machine_id}' not found.")

        # 1. Machine Override in DB
        m_cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE,
            entity_id=machine.machine_id,
            unit=unit,
        ).first()
        if m_cfg:
            return AssetMaintenanceConfig(
                unit=m_cfg.unit,
                maintenance_duration=m_cfg.maintenance_duration,
                safety_buffer=m_cfg.safety_buffer,
                yellow_threshold=m_cfg.yellow_threshold,
                orange_threshold=m_cfg.orange_threshold,
                red_threshold=m_cfg.red_threshold,
                risk_threshold_override=m_cfg.risk_threshold_override,
            )

        # 2. Machine Type DB Config
        mt_cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_MACHINE_TYPE,
            entity_id=str(machine.machine_type_id),
            unit=unit,
        ).first()
        if mt_cfg:
            return AssetMaintenanceConfig(
                unit=mt_cfg.unit,
                maintenance_duration=mt_cfg.maintenance_duration,
                safety_buffer=mt_cfg.safety_buffer,
                yellow_threshold=mt_cfg.yellow_threshold,
                orange_threshold=mt_cfg.orange_threshold,
                red_threshold=mt_cfg.red_threshold,
                risk_threshold_override=mt_cfg.risk_threshold_override,
            )

        # 3. Plant DB Config
        plant_cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_PLANT,
            entity_id=str(machine.plant_id),
            unit=unit,
        ).first()
        if plant_cfg:
            return AssetMaintenanceConfig(
                unit=plant_cfg.unit,
                maintenance_duration=plant_cfg.maintenance_duration,
                safety_buffer=plant_cfg.safety_buffer,
                yellow_threshold=plant_cfg.yellow_threshold,
                orange_threshold=plant_cfg.orange_threshold,
                red_threshold=plant_cfg.red_threshold,
                risk_threshold_override=plant_cfg.risk_threshold_override,
            )

        # 4. Company DB Config
        company_cfg = MaintenanceConfiguration.query.filter_by(
            entity_type=MaintenanceConfiguration.ENTITY_COMPANY,
            entity_id=str(machine.plant.company_id),
            unit=unit,
        ).first()
        if company_cfg:
            return AssetMaintenanceConfig(
                unit=company_cfg.unit,
                maintenance_duration=company_cfg.maintenance_duration,
                safety_buffer=company_cfg.safety_buffer,
                yellow_threshold=company_cfg.yellow_threshold,
                orange_threshold=company_cfg.orange_threshold,
                red_threshold=company_cfg.red_threshold,
                risk_threshold_override=company_cfg.risk_threshold_override,
            )

        # 5. MachineType table default columns (if unit matches)
        mtype = machine.machine_type
        if mtype and mtype.default_unit == unit:
            return AssetMaintenanceConfig(
                unit=mtype.default_unit,
                maintenance_duration=mtype.default_maintenance_duration,
                safety_buffer=mtype.default_safety_buffer,
                yellow_threshold=mtype.default_yellow_threshold,
                orange_threshold=mtype.default_orange_threshold,
                red_threshold=mtype.default_red_threshold,
            )

        # 6. Fallback to ConfigManager defaults
        mgr = ConfigManager()
        return mgr.resolve_config(machine_id=machine_id, unit=unit)
