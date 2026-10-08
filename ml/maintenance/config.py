"""
YANTRAASTRA Maintenance Configuration Module
Implements multi-level configuration precedence:
Machine override -> Machine Type default -> Plant/Company default.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class AssetMaintenanceConfig:
    """
    Configuration parameters for maintenance operations on an asset.
    All temporal values must share the same unit ('hours' or 'cycles').
    """
    unit: str  # 'hours' or 'cycles'
    maintenance_duration: float
    safety_buffer: float
    # Alert thresholds in the same unit (remaining safe window to trigger alert)
    yellow_threshold: float = 24.0  # Plan maintenance when remaining safe window <= yellow
    orange_threshold: float = 12.0  # Warning when remaining safe window <= orange
    red_threshold: float = 4.0      # Critical when remaining safe window <= red
    risk_threshold_override: float = 0.70  # Calibrated probability to force alert escalation

    def __post_init__(self):
        if self.unit not in {"hours", "cycles"}:
            raise ValueError(f"Invalid unit '{self.unit}'. Must be 'hours' or 'cycles'.")
        if self.maintenance_duration < 0:
            raise ValueError("maintenance_duration must be non-negative.")
        if self.safety_buffer < 0:
            raise ValueError("safety_buffer must be non-negative.")
        if not (self.red_threshold <= self.orange_threshold <= self.yellow_threshold):
            raise ValueError(
                f"Threshold precedence error: expected red ({self.red_threshold}) <= "
                f"orange ({self.orange_threshold}) <= yellow ({self.yellow_threshold})"
            )


class ConfigManager:
    """
    Resolves configuration settings across hierarchy:
    1. Machine Override
    2. Machine Type Default
    3. Plant Default
    """

    def __init__(self, plant_defaults: Optional[Dict[str, AssetMaintenanceConfig]] = None):
        self.plant_defaults: Dict[str, AssetMaintenanceConfig] = plant_defaults or {
            "hours": AssetMaintenanceConfig(
                unit="hours",
                maintenance_duration=6.0,
                safety_buffer=2.0,
                yellow_threshold=24.0,
                orange_threshold=12.0,
                red_threshold=4.0,
            ),
            "cycles": AssetMaintenanceConfig(
                unit="cycles",
                maintenance_duration=15.0,
                safety_buffer=5.0,
                yellow_threshold=50.0,
                orange_threshold=25.0,
                red_threshold=10.0,
            ),
        }
        self.machine_type_configs: Dict[str, AssetMaintenanceConfig] = {}
        self.machine_configs: Dict[str, AssetMaintenanceConfig] = {}

    def register_machine_type(self, machine_type: str, config: AssetMaintenanceConfig) -> None:
        self.machine_type_configs[machine_type] = config

    def register_machine(self, machine_id: str, config: AssetMaintenanceConfig) -> None:
        self.machine_configs[machine_id] = config

    def resolve_config(
        self,
        machine_id: str,
        unit: str,
        machine_type: Optional[str] = None
    ) -> AssetMaintenanceConfig:
        """
        Resolves effective configuration following strict precedence:
        Machine Override -> Machine Type -> Plant Default
        """
        if machine_id in self.machine_configs:
            cfg = self.machine_configs[machine_id]
            if cfg.unit != unit:
                raise ValueError(f"Machine {machine_id} configured with unit '{cfg.unit}' incompatible with '{unit}'")
            return cfg

        if machine_type and machine_type in self.machine_type_configs:
            cfg = self.machine_type_configs[machine_type]
            if cfg.unit != unit:
                raise ValueError(f"Machine type {machine_type} configured with unit '{cfg.unit}' incompatible with '{unit}'")
            return cfg

        if unit in self.plant_defaults:
            return self.plant_defaults[unit]

        raise ValueError(f"No valid configuration found for unit '{unit}'")
