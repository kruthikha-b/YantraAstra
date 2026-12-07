"""
YANTRAASTRA Telemetry Schema Normalizer & Intelligent Alias Engine
Maps diverse industrial sensor naming conventions and units to canonical schemas.
"""

import re
from typing import Dict, Any, Tuple, Optional


class TelemetryNormalizer:
    """Normalizes raw industrial sensor headers and telemetry payloads into canonical schemas."""

    # Canonical alias dictionary for AI4I / Milling equipment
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

    IDENTIFIER_MAPPINGS = {
        "machine_id": ["machine_id", "machine", "asset_id", "asset", "device_id", "equipment_id", "equip_id"],
        "timestamp": ["timestamp", "time", "datetime", "date", "ts"],
        "Product ID": ["product_id", "product id", "productid", "product_code"],
        "UDI": ["udi", "record_id", "row_id", "id"],
    }

    @classmethod
    def _clean_key(cls, key: str) -> str:
        """Converts key to lowercase alphanumeric with single underscores."""
        k = str(key).strip().lower()
        # Replace non-alphanumeric (except underscores) with underscores
        k = re.sub(r"[^a-z0-9_]+", "_", k)
        # Collapse multiple underscores
        k = re.sub(r"_+", "_", k)
        return k.strip("_")

    @classmethod
    def normalize_payload(cls, raw_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalizes a raw telemetry dictionary:
        1. Resolves canonical sensor names via alias lookup.
        2. Detects temperatures in Celsius and auto-converts to Kelvin.
        3. Preserves original keys as fallback.
        """
        if not isinstance(raw_payload, dict):
            return raw_payload

        normalized = dict(raw_payload)

        # 1. Normalize sensor keys
        for orig_k, val in list(raw_payload.items()):
            cleaned_k = cls._clean_key(orig_k)
            if cleaned_k in cls.AI4I_KEY_MAPPINGS:
                canonical_k = cls.AI4I_KEY_MAPPINGS[cleaned_k]
                normalized[canonical_k] = val

        # 2. Check and normalize identifier aliases
        for canonical_id, aliases in cls.IDENTIFIER_MAPPINGS.items():
            if canonical_id not in normalized:
                for alias in aliases:
                    for k, val in raw_payload.items():
                        if cls._clean_key(k) == alias:
                            normalized[canonical_id] = val
                            break
                    if canonical_id in normalized:
                        break

        # 3. Check for temperatures in Celsius and convert to Kelvin:
        # If air temp is between 0 and 100, it's almost certainly Celsius.
        air_k = "Air temperature [K]"
        proc_k = "Process temperature [K]"

        if air_k in normalized:
            try:
                val = float(normalized[air_k])
                if 0.0 <= val <= 100.0:  # Celsius range
                    normalized[air_k] = round(val + 273.15, 2)
            except (ValueError, TypeError):
                pass

        if proc_k in normalized:
            try:
                val = float(normalized[proc_k])
                if 0.0 <= val <= 150.0:  # Celsius range
                    normalized[proc_k] = round(val + 273.15, 2)
            except (ValueError, TypeError):
                pass

        # 4. If Type is missing for AI4I sensors, default to standard industrial grade 'M'
        if ("Air temperature [K]" in normalized and "Rotational speed [rpm]" in normalized) and "Type" not in normalized:
            normalized["Type"] = "M"

        return normalized
