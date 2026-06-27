"""Inbound payload normalisation and DAP calculation."""
from .settings import compute_dap, get_planting_date


def optional_float(data, *names):
    for name in names:
        if name in data and data[name] is not None:
            return float(data[name])
    return None


def normalize_payload(data):
    required_any = {
        "temperature": ["temperature", "temp", "airTemp", "temperature_inside"],
        "humidity": ["humidity", "hum", "airHumidity", "humidity_inside"],
        "tds": ["tds", "TDS"],
        "ph": ["ph", "pH"],
    }

    normalized = {}
    missing = []

    for canonical, aliases in required_any.items():
        found = next((alias for alias in aliases if alias in data), None)
        if found is None:
            missing.append(canonical)
        else:
            normalized[canonical] = data[found]

    if missing:
        raise ValueError(f"Champs manquants: {', '.join(missing)}")

    actuator_status = data.get("actuator_status") or {}

    return {
        "timestamp_dap": compute_dap(),
        "planting_date": get_planting_date().isoformat(),
        "temperature": float(normalized["temperature"]),
        "humidity": float(normalized["humidity"]),
        "temperature_outside": optional_float(data, "temperature_outside", "tempOutside"),
        "humidity_outside": optional_float(data, "humidity_outside", "humOutside"),
        "water_temperature": optional_float(data, "water_temperature", "waterTemp"),
        "water_level": optional_float(data, "water_level", "waterLevel"),
        "tds": float(normalized["tds"]),
        "ph": float(normalized["ph"]),
        "led_status": bool(actuator_status.get("led", False)),
        "led_mode": str(actuator_status.get("led_mode", "auto")),
        "pump_status": bool(actuator_status.get("pump", True)),
        "fan_status": bool(actuator_status.get("fan", True)),
    }
