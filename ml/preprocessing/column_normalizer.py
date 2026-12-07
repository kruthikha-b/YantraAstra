"""
YANTRAASTRA Column Normalizer
Flexible schema normalization mapping industrial sensor alias variations to canonical names.
"""

import re
from typing import Dict, Any


class ColumnNormalizer:
    """Normalizes raw industrial sensor headers and telemetry payloads into canonical schemas."""

    AI4I_KEY_MAPPINGS = {
        # Air temperature
        "air_temperature": "Air temperature [K]",
        "air_temp": "Air temperature [K]",
        "air_temp_k": "Air temperature [K]",
        "air_temperature_k": "Air temperature [K]",
        "air_temp_c": "Air temperature [K]",
        "ambient_temp": "Air temperature [K]",
        "ambient_temperature": "Air temperature [K]",
        "t_air": "Air temperature [K]",
        "air_temperature_[k]": "Air temperature [K]",
        "air_temperature_degk": "Air temperature [K]",
        "airtemperature": "Air temperature [K]",

        # Process temperature
        "process_temperature": "Process temperature [K]",
        "process_temp": "Process temperature [K]",
        "process_temp_k": "Process temperature [K]",
        "process_temperature_k": "Process temperature [K]",
        "proc_temp": "Process temperature [K]",
        "proc_temperature": "Process temperature [K]",
        "t_process": "Process temperature [K]",
        "process_temperature_[k]": "Process temperature [K]",
        "process_temperature_degk": "Process temperature [K]",
        "processtemperature": "Process temperature [K]",

        # Rotational speed
        "rotational_speed": "Rotational speed [rpm]",
        "rotational_speed_rpm": "Rotational speed [rpm]",
        "rotational_speed_[rpm]": "Rotational speed [rpm]",
        "speed": "Rotational speed [rpm]",
        "rpm": "Rotational speed [rpm]",
        "spindle_speed": "Rotational speed [rpm]",
        "motor_speed": "Rotational speed [rpm]",
        "rotationalspeed": "Rotational speed [rpm]",

        # Torque
        "torque": "Torque [Nm]",
        "torque_nm": "Torque [Nm]",
        "torque_[nm]": "Torque [Nm]",
        "spindle_torque": "Torque [Nm]",
        "motor_torque": "Torque [Nm]",

        # Tool wear
        "tool_wear": "Tool wear [min]",
        "tool_wear_min": "Tool wear [min]",
        "tool_wear_[min]": "Tool wear [min]",
        "wear": "Tool wear [min]",
        "wear_min": "Tool wear [min]",
        "wear_minutes": "Tool wear [min]",
        "toolwear": "Tool wear [min]",

        # Machine Type
        "type": "Type",
        "machine_type": "Type",
        "variant": "Type",
        "grade": "Type",
        "product_type": "Type",
    }

    @classmethod
    def _clean_key(cls, key: str) -> str:
        k = str(key).strip().lower()
        k = re.sub(r"[^a-z0-9_]+", "_", k)
        k = re.sub(r"_+", "_", k)
        return k.strip("_")

    @classmethod
    def normalize_dict(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Maps any alias keys to canonical names and converts Celsius to Kelvin if detected."""
        if not isinstance(data, dict):
            return data

        res = dict(data)
        for orig_k, val in list(data.items()):
            ck = cls._clean_key(orig_k)
            if ck in cls.AI4I_KEY_MAPPINGS:
                res[cls.AI4I_KEY_MAPPINGS[ck]] = val

        # Temperature unit conversion (Celsius -> Kelvin)
        air_k = "Air temperature [K]"
        proc_k = "Process temperature [K]"

        if air_k in res:
            try:
                v = float(res[air_k])
                if 0.0 <= v <= 100.0:
                    res[air_k] = round(v + 273.15, 2)
            except (ValueError, TypeError):
                pass

        if proc_k in res:
            try:
                v = float(res[proc_k])
                if 0.0 <= v <= 150.0:
                    res[proc_k] = round(v + 273.15, 2)
            except (ValueError, TypeError):
                pass

        if ("Air temperature [K]" in res and "Rotational speed [rpm]" in res) and "Type" not in res:
            res["Type"] = "M"

        return res
