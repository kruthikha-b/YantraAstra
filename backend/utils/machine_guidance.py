"""
YANTRAASTRA Machine Type Safety, Dangers & Maintenance Guidance Engine.
Provides domain-accurate operational hazards, failure modes, and actionable
maintenance recommendations per machine type, risk state, and live telemetry.
"""

from typing import Any, Dict, List, Optional


MACHINE_TYPE_PROFILES: Dict[str, Dict[str, Any]] = {
    "AI4I": {
        "display_name": "AI4I Milling Station",
        "category": "Industrial Milling & Spindle Machining",
        "description": (
            "Cross-sectional milling station monitored via thermal, rotational speed, "
            "torque, and cumulative tool-wear telemetry."
        ),
        "dangers": [
            {
                "code": "TWF",
                "title": "Tool Wear Fracture",
                "severity": "HIGH",
                "detail": (
                    "Cumulative tool flank/crater wear above ~200 minutes increases cutting friction, "
                    "dimensional inaccuracy, and risk of sudden tool-tip fracture."
                ),
            },
            {
                "code": "HDF",
                "title": "Heat Dissipation Failure",
                "severity": "HIGH",
                "detail": (
                    "When process-to-air temperature gap narrows below 8.6 K at low spindle RPM, "
                    "inadequate cooling causes thermal expansion and spindle seizure."
                ),
            },
            {
                "code": "PWF",
                "title": "Power Envelope Overload",
                "severity": "MEDIUM",
                "detail": (
                    "Torque x angular velocity outside the 3.5-9.0 kW safe envelope risks "
                    "motor winding overheat, VFD trip, and drivetrain slip."
                ),
            },
            {
                "code": "OSF",
                "title": "Mechanical Overstrain",
                "severity": "HIGH",
                "detail": (
                    "High spindle torque combined with worn tooling causes severe mechanical "
                    "overstrain on the tool holder, bearings, and workpiece fixture."
                ),
            },
        ],
        "safe_limits": [
            {"parameter": "Tool wear [min]", "safe_range": "< 180 min (Replace >= 200 min)"},
            {"parameter": "Torque [Nm]", "safe_range": "25 - 60 Nm"},
            {"parameter": "Thermal Gap (Process - Air)", "safe_range": "> 9.0 K"},
            {"parameter": "Rotational speed [rpm]", "safe_range": "1,300 - 2,200 RPM"},
        ],
        "maintenance_by_risk": {
            "GREEN": [
                "Continue routine shift inspection of cutting inserts and chip evacuation.",
                "Verify coolant level and nozzle alignment at start of shift.",
            ],
            "YELLOW": [
                "Inspect cutting tool edge for flank wear and prepare replacement insert.",
                "Check coolant flow rate and heat exchanger airflow.",
                "Review spindle torque logs for intermittent load spikes.",
            ],
            "ORANGE": [
                "Schedule tool replacement and spindle inspection before the next production batch.",
                "Verify process cooling system to maintain > 9 K thermal dissipation margin.",
                "Check feed rate and depth-of-cut parameters to reduce torque load.",
            ],
            "RED": [
                "STOP AT NEXT SAFE CYCLE: Replace worn cutting tool immediately to prevent fracture.",
                "Inspect spindle bearings, collet runout, and cooling system before restarting.",
                "Verify torque and rotational speed sensors are within calibrated tolerances.",
            ],
            "OVERDUE": [
                "EMERGENCY STOP: Halt machining immediately and lock out spindle drive.",
                "Perform full tool-holder, spindle bearing, and thermal system overhaul before restart.",
            ],
        },
    },
    "CNC": {
        "display_name": "CNC Cutting Mill",
        "category": "Discrete-Cycle High-Speed CNC Machining",
        "description": (
            "Multi-axis CNC milling center tracking spindle motor current, axial/radial "
            "depth of cut, and remaining cutting cycle horizon."
        ),
        "dangers": [
            {
                "code": "SPINDLE_OVERLOAD",
                "title": "Spindle Motor Overload & Drive Trip",
                "severity": "HIGH",
                "detail": (
                    "Excessive spindle current during deep axial/radial cuts (ADOC/RDOC) "
                    "overheats stator windings and risks sudden drive faults mid-pass."
                ),
            },
            {
                "code": "INSERT_CHIPPING",
                "title": "Cutting Insert Chipping & Workpiece Scrap",
                "severity": "HIGH",
                "detail": (
                    "Cyclic impact fatigue near end of cutting cycle life leads to insert "
                    "chipping, poor surface finish, and damaged tool holders."
                ),
            },
            {
                "code": "CHATTER",
                "title": "Harmonic Chatter & Spindle Runout",
                "severity": "MEDIUM",
                "detail": (
                    "Unstable radial/axial engagement induces chatter vibrations that accelerate "
                    "spindle bearing wear and loosen drawbar retention."
                ),
            },
            {
                "code": "CYCLE_BREACH",
                "title": "Missed Cycle Replacement Window",
                "severity": "HIGH",
                "detail": (
                    "Continuing production past the Latest Safe Start cycle count leaves "
                    "insufficient margin for planned tool indexing before failure."
                ),
            },
        ],
        "safe_limits": [
            {"parameter": "Spindle Current", "safe_range": "< 30 A nominal"},
            {"parameter": "Axial Depth of Cut (ADOC)", "safe_range": "<= 2.0 mm"},
            {"parameter": "Radial Depth of Cut (RDOC)", "safe_range": "<= 1.2 mm"},
            {"parameter": "Remaining Cycle Window", "safe_range": "Start maintenance before LSS <= 0 cycles"},
        ],
        "maintenance_by_risk": {
            "GREEN": [
                "Monitor spindle current baseline and chip-load consistency per cycle.",
                "Perform standard tool-changer pocket cleaning and air-blast check.",
            ],
            "YELLOW": [
                "Stage replacement carbide inserts and pre-measure tool length offsets.",
                "Inspect cutting edges for micro-chipping or built-up edge.",
            ],
            "ORANGE": [
                "Plan tool indexing/replacement within the remaining safe cycle window.",
                "Check spindle taper cleanliness, drawbar clamping force, and coolant pressure.",
            ],
            "RED": [
                "CRITICAL CYCLE WINDOW: Complete current pass safely and replace cutting tool immediately.",
                "Inspect spindle runout, tool holder balance, and axis backlash before resuming.",
            ],
            "OVERDUE": [
                "EMERGENCY: Safe cycle window expired. Do not start a new cutting batch.",
                "Lock out CNC spindle, replace tooling, and run dry-cycle calibration check.",
            ],
        },
    },
    "PRONOSTIA": {
        "display_name": "PRONOSTIA Bearing Rig",
        "category": "High-Speed Rotating Bearing & Vibration Diagnostics",
        "description": (
            "Rotating bearing testbed/assembly monitored via horizontal & vertical "
            "accelerometers for continuous Remaining Useful Life (RUL) estimation in hours."
        ),
        "dangers": [
            {
                "code": "SPALLING",
                "title": "Rolling-Element Fatigue & Race Spalling",
                "severity": "HIGH",
                "detail": (
                    "Rising horizontal/vertical RMS vibration indicates progressive surface fatigue, "
                    "pitting, or spalling on inner/outer bearing races."
                ),
            },
            {
                "code": "IMPACTS",
                "title": "High-Impact Shock & Cage Instability",
                "severity": "HIGH",
                "detail": (
                    "Spikes in peak acceleration and kurtosis (>4.0) indicate cracked rolling "
                    "elements, debris indentation, or bearing cage distress."
                ),
            },
            {
                "code": "SEIZURE",
                "title": "Lubrication Breakdown & Thermal Seizure",
                "severity": "CRITICAL",
                "detail": (
                    "Unchecked bearing degradation leads to metal-on-metal friction, thermal runaway, "
                    "and sudden shaft seizure damaging adjacent couplings."
                ),
            },
            {
                "code": "LSS_BREACH",
                "title": "Safety Buffer & LSS Expiration",
                "severity": "HIGH",
                "detail": (
                    "Operating past the Latest Safe Start leaves fewer hours than required to "
                    "safely tear down, swap, and re-align the bearing assembly."
                ),
            },
        ],
        "safe_limits": [
            {"parameter": "Horizontal / Vertical RMS", "safe_range": "< 1.0 g nominal"},
            {"parameter": "Peak Acceleration", "safe_range": "< 3.0 g"},
            {"parameter": "Kurtosis", "safe_range": "2.5 - 4.0 (Impulsive > 4.5)"},
            {"parameter": "Intervention Window", "safe_range": "Begin bearing swap before LSS <= 0 hours"},
        ],
        "maintenance_by_risk": {
            "GREEN": [
                "Continue continuous accelerometer monitoring and periodic oil/grease inspection.",
                "Verify bearing housing temperature and shaft coupling alignment.",
            ],
            "YELLOW": [
                "Inspect bearing lubrication quality and check for metallic wear particles.",
                "Prepare spare bearing cartridge and schedule teardown before LSS deadline.",
            ],
            "ORANGE": [
                "URGENT PREPARATION: Mobilize maintenance crew and bearing puller/heater tools.",
                "Increase vibration sampling checks and verify bearing housing temperature.",
            ],
            "RED": [
                "CRITICAL: Begin bearing replacement immediately — Latest Safe Start window is nearly exhausted.",
                "Inspect shaft journal, housing bore, and laser shaft alignment during replacement.",
            ],
            "OVERDUE": [
                "EMERGENCY SHUTDOWN: Safe maintenance window expired; high risk of bearing seizure.",
                "Stop rotating shaft immediately and perform full bearing & shaft inspection.",
            ],
        },
    },
    "GENERIC": {
        "display_name": "Industrial Rotating / Machining Asset",
        "category": "General Predictive Maintenance Asset",
        "description": (
            "Monitored industrial equipment evaluated for mechanical degradation, "
            "thermal stability, and operational failure risk."
        ),
        "dangers": [
            {
                "code": "WEAR",
                "title": "Progressive Component & Tool Wear",
                "severity": "HIGH",
                "detail": "Extended runtime without inspection increases mechanical play, friction, and breakage risk.",
            },
            {
                "code": "THERMAL",
                "title": "Thermal Overload & Cooling Drift",
                "severity": "MEDIUM",
                "detail": "Insufficient cooling or elevated ambient heat degrades lubricants and tolerances.",
            },
            {
                "code": "LOAD",
                "title": "Torque / Power Overstrain",
                "severity": "HIGH",
                "detail": "Sustained high torque or drive current accelerates fatigue across bearings and shafts.",
            },
        ],
        "safe_limits": [
            {"parameter": "Calibrated Failure Risk", "safe_range": "< 50% (Warning >= 50%, Critical >= 85%)"},
            {"parameter": "Thermal Margin", "safe_range": "Stable cooling differential"},
        ],
        "maintenance_by_risk": {
            "GREEN": ["Continue standard preventive inspection schedule."],
            "YELLOW": ["Inspect wear components and plan preventive maintenance."],
            "ORANGE": ["Prepare spare parts and schedule maintenance intervention soon."],
            "RED": ["Stop at next safe opportunity and perform immediate diagnostic inspection."],
            "OVERDUE": ["Emergency stop and full maintenance overhaul required immediately."],
        },
    },
}


def resolve_machine_category(machine_type_name: Optional[str], machine_id: Optional[str] = None) -> str:
    """Resolves canonical machine category key ('AI4I', 'CNC', 'PRONOSTIA', or 'GENERIC')."""
    mt = (machine_type_name or "").upper()
    mid = (machine_id or "").upper()
    if "PRON" in mt or "BEARING" in mt or "FEMTO" in mt or "PRON" in mid:
        return "PRONOSTIA"
    if "CNC" in mt or "CNC" in mid:
        return "CNC"
    if "AI4I" in mt or "MILL" in mt or "MILL" in mid:
        return "AI4I"
    return "GENERIC"


def _to_float(val: Any) -> Optional[float]:
    try:
        if val is None or isinstance(val, bool):
            return None
        return float(val)
    except (TypeError, ValueError):
        return None


def get_machine_guidance(
    machine_type_name: Optional[str],
    machine_id: Optional[str] = None,
    risk_state: Optional[str] = None,
    sensor_data: Optional[Dict[str, Any]] = None,
    horizon_value: Optional[float] = None,
    horizon_unit: Optional[str] = None,
    latest_safe_start: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Returns machine-type dangers, operating limits, and dynamically prioritized
    maintenance suggestions tailored to risk state and latest telemetry.
    """
    category = resolve_machine_category(machine_type_name, machine_id)
    profile = MACHINE_TYPE_PROFILES.get(category, MACHINE_TYPE_PROFILES["GENERIC"])

    norm_state = (risk_state or "GREEN").upper()
    if norm_state == "HEALTHY":
        norm_state = "GREEN"
    elif norm_state == "WARNING":
        norm_state = "YELLOW"
    elif norm_state == "CRITICAL":
        norm_state = "RED"

    base_actions: List[str] = list(
        profile["maintenance_by_risk"].get(norm_state, profile["maintenance_by_risk"]["GREEN"])
    )

    dynamic_triggers: List[str] = []
    sensors = sensor_data or {}

    if category == "AI4I":
        wear = _to_float(sensors.get("Tool wear [min]") or sensors.get("tool_wear"))
        torque = _to_float(sensors.get("Torque [Nm]") or sensors.get("torque"))
        air_t = _to_float(sensors.get("Air temperature [K]") or sensors.get("air_temperature"))
        proc_t = _to_float(sensors.get("Process temperature [K]") or sensors.get("process_temperature"))
        rpm = _to_float(sensors.get("Rotational speed [rpm]") or sensors.get("rotational_speed"))

        if wear is not None and wear >= 200:
            dynamic_triggers.append(
                f"High tool wear detected ({wear:.0f} min >= 200 min): replace cutting insert immediately."
            )
        elif wear is not None and wear >= 150:
            dynamic_triggers.append(
                f"Tool wear approaching limit ({wear:.0f} min): inspect cutting edge and stage replacement."
            )

        if air_t is not None and proc_t is not None:
            gap = proc_t - air_t
            if gap < 8.6:
                dynamic_triggers.append(
                    f"Low thermal dissipation gap ({gap:.1f} K < 8.6 K): inspect coolant pump, chiller, and airflow."
                )

        if torque is not None and torque > 60.0:
            dynamic_triggers.append(
                f"Elevated spindle torque ({torque:.1f} Nm > 60 Nm): verify feed rate and check for spindle binding."
            )
        if rpm is not None and torque is not None:
            power_w = torque * (rpm * 2.0 * 3.14159265 / 60.0)
            if power_w < 3500 or power_w > 9000:
                dynamic_triggers.append(
                    f"Mechanical power out of nominal 3.5-9.0 kW band ({power_w / 1000.0:.2f} kW): inspect drive load."
                )

    elif category == "CNC":
        curr = _to_float(sensors.get("spindle_current"))
        adoc = _to_float(sensors.get("adoc"))
        rdoc = _to_float(sensors.get("rdoc"))
        if curr is not None and curr > 30.0:
            dynamic_triggers.append(
                f"High spindle current ({curr:.1f} A > 30 A): check tool sharpness and reduce cutting load."
            )
        if adoc is not None and adoc > 2.0:
            dynamic_triggers.append(
                f"Deep axial cut detected (ADOC {adoc:.2f} mm): inspect tool deflection and chatter marks."
            )
        if rdoc is not None and rdoc > 1.2:
            dynamic_triggers.append(
                f"High radial cut engagement (RDOC {rdoc:.2f} mm): inspect insert edges for thermal cracking."
            )

    elif category == "PRONOSTIA":
        h_rms = _to_float(sensors.get("ch_h_rms"))
        v_rms = _to_float(sensors.get("ch_v_rms"))
        h_peak = _to_float(sensors.get("ch_h_peak"))
        kurt = _to_float(sensors.get("ch_h_kurtosis"))
        if h_rms is not None and h_rms > 1.2:
            dynamic_triggers.append(
                f"Elevated horizontal vibration ({h_rms:.2f} g): inspect inner/outer bearing race for spalling."
            )
        if v_rms is not None and v_rms > 1.2:
            dynamic_triggers.append(
                f"Elevated vertical vibration ({v_rms:.2f} g): check shaft alignment and mount stiffness."
            )
        if h_peak is not None and h_peak > 3.5:
            dynamic_triggers.append(
                f"High peak shock acceleration ({h_peak:.2f} g): inspect rolling elements and lubrication film."
            )
        if kurt is not None and kurt > 4.5:
            dynamic_triggers.append(
                f"High kurtosis ({kurt:.2f} > 4.5): impulsive bearing impacts detected; prioritize teardown."
            )

    if latest_safe_start is not None and horizon_unit:
        if latest_safe_start <= 0:
            dynamic_triggers.insert(
                0,
                f"Latest Safe Start has expired ({latest_safe_start:.1f} {horizon_unit}): immediate intervention required.",
            )
        elif norm_state in ("YELLOW", "ORANGE", "RED"):
            dynamic_triggers.insert(
                0,
                f"Begin maintenance within {latest_safe_start:.1f} {horizon_unit} "
                f"(estimated failure horizon: {horizon_value:.1f} {horizon_unit})."
                if horizon_value is not None
                else f"Begin maintenance within {latest_safe_start:.1f} {horizon_unit}.",
            )

    urgency_label = {
        "GREEN": "Routine Monitoring",
        "YELLOW": "Plan Preventive Maintenance",
        "ORANGE": "Schedule Prompt Intervention",
        "RED": "Immediate Maintenance Required",
        "OVERDUE": "Emergency Stop & Overhaul",
    }.get(norm_state, "Routine Monitoring")

    return {
        "category": category,
        "display_name": profile["display_name"],
        "category_label": profile["category"],
        "description": profile["description"],
        "urgency": urgency_label,
        "dangers": profile["dangers"],
        "safe_limits": profile["safe_limits"],
        "recommended_actions": dynamic_triggers + base_actions,
        "sensor_triggered_actions": dynamic_triggers,
    }


def format_human_alert(
    alert_state: str,
    machine_id: str,
    machine_name: Optional[str] = None,
    machine_type_name: Optional[str] = None,
    calibrated_risk: Optional[float] = None,
    safe_window_remaining: Optional[float] = None,
    unit: Optional[str] = None,
    horizon_value: Optional[float] = None,
    sensor_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """
    Produces clear, plain-English alert title, summary, and next-step action
    for operators and engineers.
    """
    state = (alert_state or "YELLOW").upper()
    label = f"{machine_name} ({machine_id})" if machine_name else machine_id
    risk_pct = f"{calibrated_risk * 100:.1f}%" if calibrated_risk is not None else None

    titles = {
        "OVERDUE": "Maintenance Window Expired — Immediate Action",
        "RED": "Critical Failure Risk — Act Now",
        "ORANGE": "High Risk Warning — Prepare Maintenance",
        "YELLOW": "Early Warning — Plan Maintenance",
        "GREEN": "Returned to Normal Operation",
    }
    title = titles.get(state, f"{state} Risk Alert")

    if safe_window_remaining is not None and unit:
        if state == "OVERDUE" or safe_window_remaining <= 0:
            when_str = (
                f"The safe maintenance start deadline for {label} has passed"
                + (f" (estimated {horizon_value:.1f} {unit} left before failure)." if horizon_value is not None else ".")
            )
        else:
            when_str = (
                f"Only {safe_window_remaining:.1f} {unit} left to start maintenance safely on {label}"
                + (f" (estimated failure in {horizon_value:.1f} {unit})." if horizon_value is not None else ".")
            )
    elif risk_pct is not None:
        if state == "RED":
            when_str = f"{label} reached a critical {risk_pct} failure probability."
        elif state == "ORANGE":
            when_str = f"{label} shows elevated {risk_pct} failure probability."
        elif state == "YELLOW":
            when_str = f"{label} shows rising {risk_pct} failure probability."
        else:
            when_str = f"{label} is operating normally ({risk_pct} failure risk)."
    else:
        when_str = f"{label} entered {state} risk state."

    guidance = get_machine_guidance(
        machine_type_name=machine_type_name,
        machine_id=machine_id,
        risk_state=state,
        sensor_data=sensor_data,
        horizon_value=horizon_value,
        horizon_unit=unit,
        latest_safe_start=safe_window_remaining,
    )
    actions = guidance.get("recommended_actions") or []
    next_action = actions[0] if actions else "Inspect equipment and create a maintenance work order."

    return {
        "title": title,
        "plain_summary": when_str,
        "recommended_action": next_action,
    }

