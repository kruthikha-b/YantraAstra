"""
YANTRAASTRA Telemetry Ingestion Service
Supports:
1. Individual machine telemetry ingestion
2. Bulk CSV batch upload
3. Generic REST ingestion for third-party streaming integration
Strictly separates physical machine_id from source_record_id (e.g. AI4I Product ID).
Validates schema against MachineType configuration without fabricating missing sensor fields.
"""

from typing import Dict, Any, List, Optional, Tuple
import io
import csv
import time
from datetime import datetime
from backend.extensions import db
from backend.models.machine import Machine, MachineType
from backend.models.telemetry import TelemetryRecord
from backend.errors.handlers import BadRequestError, NotFoundError, ValidationError, ConflictError


class TelemetryService:
    @staticmethod
    def validate_and_extract_identifiers(
        payload: Dict[str, Any],
        machine_id: Optional[str] = None,
    ) -> Tuple[str, Optional[str], Optional[str], float, Dict[str, Any]]:
        """
        Validates telemetry record, ensuring machine_id is never confused with source_record_id.
        Returns: (machine_id, source_record_id, source_id_type, timestamp, raw_sensors)
        """
        if not isinstance(payload, dict):
            raise BadRequestError("Telemetry payload must be a JSON object.")

        from backend.utils.telemetry_normalizer import TelemetryNormalizer
        payload = TelemetryNormalizer.normalize_payload(payload)

        # Resolve persistent physical machine_id
        resolved_mid = machine_id or payload.get("machine_id")
        if not resolved_mid or not str(resolved_mid).strip():
            raise BadRequestError("machine_id (persistent physical identifier) is required.")
        resolved_mid = str(resolved_mid).strip()

        # Extract source dataset / record identifiers
        if "Product ID" in payload:
            source_record_id = str(payload["Product ID"])
            source_id_type = "PRODUCT_ID"
        elif "product_id" in payload:
            source_record_id = str(payload["product_id"])
            source_id_type = "PRODUCT_ID"
        elif "UDI" in payload:
            source_record_id = str(payload["UDI"])
            source_id_type = "UDI"
        elif "udi" in payload:
            source_record_id = str(payload["udi"])
            source_id_type = "UDI"
        elif "record_id" in payload:
            source_record_id = str(payload["record_id"])
            source_id_type = "RECORD_ID"
        else:
            source_record_id = payload.get("source_record_id")
            source_id_type = payload.get("source_id_type")

        # Resolve and validate timestamp
        raw_ts = payload.get("timestamp")
        if raw_ts is None:
            ts = time.time()
        else:
            try:
                ts = float(raw_ts)
            except (ValueError, TypeError):
                raise ValidationError("Invalid timestamp format. Must be numeric Unix timestamp.")

        # Clean sensor fields (preserve raw values without inventing fields)
        reserved_keys = {"machine_id", "source_record_id", "source_id_type", "timestamp"}
        raw_sensors = {k: v for k, v in payload.items() if k not in reserved_keys}

        return resolved_mid, source_record_id, source_id_type, ts, raw_sensors

    @staticmethod
    def ingest_single(
        machine_id: str,
        telemetry_data: Dict[str, Any],
    ) -> TelemetryRecord:
        """Ingests a single telemetry payload for a verified physical machine and auto-evaluates risk."""
        resolved_mid, src_id, src_type, ts, raw_sensors = TelemetryService.validate_and_extract_identifiers(
            payload=telemetry_data,
            machine_id=machine_id,
        )

        machine = Machine.query.filter_by(machine_id=resolved_mid).first()
        if not machine:
            raise NotFoundError(f"Physical machine '{resolved_mid}' does not exist.")

        # Validate schema if machine_type defines required sensors
        mtype = machine.machine_type
        if mtype and mtype.schema_config and "required_sensors" in mtype.schema_config:
            required = mtype.schema_config["required_sensors"]
            missing = [s for s in required if s not in raw_sensors and s not in telemetry_data]
            if missing:
                raise ValidationError(f"Missing required sensor telemetry fields for machine type '{mtype.name}': {missing}")

        # Check for duplicate record (same machine_id and exact timestamp)
        existing = TelemetryRecord.query.filter_by(
            machine_id=resolved_mid,
            timestamp=ts,
        ).first()
        if existing:
            raise ConflictError(f"Duplicate telemetry record detected for machine '{resolved_mid}' at timestamp {ts}.")

        record = TelemetryRecord(
            machine_id=resolved_mid,
            source_record_id=src_id,
            source_id_type=src_type,
            timestamp=ts,
            raw_data=raw_sensors,
        )
        db.session.add(record)
        db.session.commit()

        # Automated prediction execution on new telemetry
        try:
            from backend.services.ml_prediction_service import MLPredictionService
            inference_payload = dict(raw_sensors)
            inference_payload["timestamp"] = ts
            if src_id:
                inference_payload["source_record_id"] = src_id
            if src_type:
                inference_payload["source_id_type"] = src_type
            MLPredictionService.predict_for_machine(
                machine_id=resolved_mid,
                telemetry_payload=inference_payload,
                explain=True,
            )
        except Exception:
            pass

        return record

    @staticmethod
    def ingest_bulk_csv(
        csv_content: str,
        default_machine_id: Optional[str] = None,
        auto_create_plant_id: Optional[int] = None,
        company_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Parses and ingests telemetry rows from CSV string or stream.
        Preserves machine schema variability without fabricating missing columns.
        Automatically executes the unified prediction pipeline for all updated machines.
        """
        if not csv_content or not csv_content.strip():
            raise BadRequestError("CSV content is empty.")

        reader = csv.DictReader(io.StringIO(csv_content.strip()))
        if not reader.fieldnames:
            raise BadRequestError("CSV must contain valid header columns.")

        records_to_create = []
        errors = []
        row_idx = 0

        # Keep track of the most recent telemetry point per machine to execute automated inference
        latest_telemetry_by_machine: Dict[str, Dict[str, Any]] = {}

        for row in reader:
            row_idx += 1
            try:
                # Clean row values: convert numeric strings where applicable
                cleaned_row = {}
                for k, v in row.items():
                    if k is None:
                        continue
                    k_str = k.strip()
                    v_str = v.strip() if v is not None else ""
                    try:
                        # Attempt integer then float conversion
                        if "." in v_str:
                            cleaned_row[k_str] = float(v_str)
                        else:
                            cleaned_row[k_str] = int(v_str)
                    except ValueError:
                        cleaned_row[k_str] = v_str

                mid, src_id, src_type, ts, raw_sensors = TelemetryService.validate_and_extract_identifiers(
                    payload=cleaned_row,
                    machine_id=default_machine_id,
                )

                machine = Machine.query.filter_by(machine_id=mid).first()
                if machine and company_id is not None and machine.plant and machine.plant.company_id != company_id:
                    errors.append({"row": row_idx, "error": f"Machine '{mid}' belongs to another organization."})
                    continue
                if not machine:
                    if auto_create_plant_id:
                        m_type = MachineType.query.first()
                        if not m_type:
                            m_type = MachineType(name="AI4I_MILLING_STATION", default_unit="hours")
                            db.session.add(m_type)
                            db.session.flush()
                        machine = Machine(
                            machine_id=mid,
                            name=f"Equipment {mid}",
                            machine_type_id=m_type.id,
                            plant_id=auto_create_plant_id,
                            operational_status=Machine.STATUS_ACTIVE,
                            risk_state=Machine.RISK_GREEN,
                        )
                        db.session.add(machine)
                        db.session.flush()
                    else:
                        errors.append({"row": row_idx, "error": f"Machine '{mid}' not found."})
                        continue

                records_to_create.append(
                    TelemetryRecord(
                        machine_id=mid,
                        source_record_id=src_id,
                        source_id_type=src_type,
                        timestamp=ts,
                        raw_data=raw_sensors,
                    )
                )

                # Track latest row per machine for automated inference
                if mid not in latest_telemetry_by_machine or ts > latest_telemetry_by_machine[mid]["timestamp"]:
                    row_inf = dict(raw_sensors)
                    row_inf["timestamp"] = ts
                    if src_id:
                        row_inf["source_record_id"] = src_id
                    if src_type:
                        row_inf["source_id_type"] = src_type
                    latest_telemetry_by_machine[mid] = {
                        "timestamp": ts,
                        "payload": row_inf,
                    }

            except Exception as e:
                errors.append({"row": row_idx, "error": str(e)})

        if records_to_create:
            db.session.bulk_save_objects(records_to_create)
            db.session.commit()

        # Automated post-upload inference execution
        evaluated_machines = []
        if latest_telemetry_by_machine:
            from backend.services.ml_prediction_service import MLPredictionService
            for mid, info in latest_telemetry_by_machine.items():
                try:
                    pred_res = MLPredictionService.predict_for_machine(
                        machine_id=mid,
                        telemetry_payload=info["payload"],
                        explain=True,
                    )
                    evaluated_machines.append({
                        "machine_id": mid,
                        "risk_state": pred_res.get("alert_state"),
                        "failure_probability": pred_res.get("failure_probability_calibrated"),
                    })
                except Exception as e:
                    errors.append({"machine_id": mid, "inference_warning": str(e)})

        return {
            "ingested_count": len(records_to_create),
            "errors_count": len(errors),
            "errors": errors[:50],  # capped for clean reporting
            "evaluated_machines": evaluated_machines,
        }

    @staticmethod
    def get_machine_telemetry_query(machine_id: str):
        """Returns ordered telemetry query for a machine."""
        machine = Machine.query.filter_by(machine_id=machine_id).first()
        if not machine:
            raise NotFoundError(f"Machine '{machine_id}' not found.")
        return TelemetryRecord.query.filter_by(machine_id=machine_id).order_by(TelemetryRecord.timestamp.desc())
