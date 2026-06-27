"""Application service layer."""
import json

from flask import current_app

from .automation import get_automation_payload
from .db_models import Reading
from .extensions import db
from .schemas import normalize_payload


def process_payload(data):
    """Normalise a payload, run the hybrid decision and attach sensor data."""
    import pandas as pd

    from .decision import final_hybrid_decision
    from .ml import get_bundle

    payload = normalize_payload(data)
    bundle = get_bundle()

    row = pd.Series({
        "Humidity (%)": payload["humidity"],
        "TDS Value (ppm)": payload["tds"],
        "pH Level": payload["ph"],
        "DAP": payload["timestamp_dap"],
        # Kept for the trained Isolation Forest feature contract.
        "Growth Days": payload["timestamp_dap"],
        "Water Level (%)": payload["water_level"],
        "Water Temperature (C)": payload["water_temperature"],
        "Temperature Outside (C)": payload["temperature_outside"],
        "Humidity Outside (%)": payload["humidity_outside"],
        "Temperature Column": bundle.temp_col,
    })
    row[bundle.temp_col] = payload["temperature"]

    result = final_hybrid_decision(row)
    result["sensor_data"] = payload
    result["dap"] = payload["timestamp_dap"]
    result["planting_date"] = payload["planting_date"]
    result["automation"] = get_automation_payload()

    return result


def save_reading(result):
    payload = result["sensor_data"]

    reading = Reading(
        temperature=payload["temperature"],
        humidity=payload["humidity"],
        temperature_outside=payload.get("temperature_outside"),
        humidity_outside=payload.get("humidity_outside"),
        water_temperature=payload.get("water_temperature"),
        water_level=payload.get("water_level"),
        tds=payload["tds"],
        ph=payload["ph"],
        dap=payload["timestamp_dap"],
        growth_days=payload["timestamp_dap"],
        planting_date=payload["planting_date"],
        led_status=payload.get("led_status"),
        led_mode=payload.get("led_mode"),
        final_decision=result["final_decision"],
        fuzzy_recommendation=result.get("fuzzy_recommendation"),
        actuator_command=result["actuator_command"],
        anomaly=result.get("anomaly"),
        anomaly_score=result.get("anomaly_score"),
        severity=result.get("severity"),
        result_json=json.dumps(result),
    )

    db.session.add(reading)
    db.session.commit()
    return reading


def get_history():
    limit = current_app.config["MAX_HISTORY"]
    rows = Reading.query.order_by(Reading.id.desc()).limit(limit).all()
    return [json.loads(row.result_json) for row in reversed(rows)]


def get_latest():
    row = Reading.query.order_by(Reading.id.desc()).first()
    if row is None:
        return None
    return json.loads(row.result_json)
