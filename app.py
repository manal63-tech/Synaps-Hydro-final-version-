from collections import deque
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request
import joblib
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
MAX_HISTORY = 100

scaler = joblib.load(MODEL_DIR / "scaler.pkl")
iso_model = joblib.load(MODEL_DIR / "isolation_forest.pkl")
TEMP_COL = joblib.load(MODEL_DIR / "temp_col.pkl")
FEATURES = joblib.load(MODEL_DIR / "features.pkl")

app = Flask(__name__)

history = deque(maxlen=MAX_HISTORY)
latest_result = None


def trapezoid(x, a, b, c, d):
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if a <= x < b:
        if b == a:
            return 1.0
        return (x - a) / (b - a)
    if c < x <= d:
        if d == c:
            return 1.0
        return (d - x) / (d - c)
    return 0.0


def triangle(x, a, b, c):
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    if a < x < b:
        return (x - a) / (b - a)
    if b < x < c:
        return (c - x) / (c - b)
    return 0.0


def growth_stage_membership(day):
    vegetative = trapezoid(day, 1, 1, 12, 16)
    active = triangle(day, 12, 18, 24)
    mature = trapezoid(day, 20, 24, 48, 48)

    total = vegetative + active + mature

    if total == 0:
        return {
            "vegetative": 0.0,
            "active": 0.0,
            "mature": 1.0
        }

    return {
        "vegetative": vegetative / total,
        "active": active / total,
        "mature": mature / total
    }


def fuzzy_tds_limits(day):
    memberships = growth_stage_membership(day)

    tds_min = (
        memberships["vegetative"] * 400 +
        memberships["active"] * 500 +
        memberships["mature"] * 700
    )

    tds_max = (
        memberships["vegetative"] * 500 +
        memberships["active"] * 700 +
        memberships["mature"] * 840
    )

    return tds_min, tds_max


def tds_band_error(tds, day):
    tds_min, tds_max = fuzzy_tds_limits(day)

    if tds < tds_min:
        return tds - tds_min
    if tds > tds_max:
        return tds - tds_max
    return 0.0


def fuzzy_ph_limits(day):
    memberships = growth_stage_membership(day)

    ph_min = 5.5
    ph_max = (
        memberships["vegetative"] * 6.0 +
        memberships["active"] * 6.2 +
        memberships["mature"] * 6.5
    )

    return ph_min, ph_max


def ph_band_error(ph, day):
    ph_min, ph_max = fuzzy_ph_limits(day)

    if ph < ph_min:
        return ph - ph_min
    if ph > ph_max:
        return ph - ph_max
    return 0.0


def fuzzy_tds_controller(tds_error):
    low_big = trapezoid(tds_error, -500, -500, -180, -80)
    low_small = triangle(tds_error, -150, -60, 0)
    ok = triangle(tds_error, -70, 0, 70)
    high_small = triangle(tds_error, 0, 60, 150)
    high_big = trapezoid(tds_error, 80, 180, 500, 500)

    rules = {
        "add_strong": low_big,
        "add_light": low_small,
        "stable": ok,
        "reduce_light": high_small,
        "reduce_strong": high_big
    }

    output_values = {
        "add_strong": 80,
        "add_light": 35,
        "stable": 0,
        "reduce_light": -35,
        "reduce_strong": -80
    }

    numerator = 0.0
    denominator = 0.0

    for rule, activation in rules.items():
        numerator += activation * output_values[rule]
        denominator += activation

    if denominator == 0:
        return 0.0

    return numerator / denominator


def fuzzy_ph_controller(ph_error):
    if ph_error == 0:
        return 0.0

    if ph_error > 0:
        if ph_error < 0.1:
            return -20.0
        if ph_error < 0.3:
            return -40.0
        return -80.0

    if ph_error < 0:
        if ph_error > -0.1:
            return 20.0
        if ph_error > -0.3:
            return 40.0
        return 80.0

    return 0.0


def fuzzy_agronomic_decision(row):
    day = row["Growth Days"]
    tds = row["TDS Value (ppm)"]
    ph = row["pH Level"]

    tds_min, tds_max = fuzzy_tds_limits(day)
    ph_min, ph_max = fuzzy_ph_limits(day)

    tds_error = tds_band_error(tds, day)
    ph_error = ph_band_error(ph, day)

    nutrient_action = fuzzy_tds_controller(tds_error)
    ph_action = fuzzy_ph_controller(ph_error)

    if abs(nutrient_action) < 20 and abs(ph_action) < 20:
        diagnosis = "Healthy"
    elif abs(ph_action) > abs(nutrient_action):
        diagnosis = "Lower pH" if ph_action < 0 else "Increase pH"
    else:
        diagnosis = "Add Nutrients" if nutrient_action > 0 else "Reduce Nutrients"

    return {
        "diagnosis": diagnosis,
        "tds_min": round(float(tds_min), 2),
        "tds_max": round(float(tds_max), 2),
        "ph_min": round(float(ph_min), 2),
        "ph_max": round(float(ph_max), 2),
        "tds_error": round(float(tds_error), 2),
        "ph_error": round(float(ph_error), 2),
        "nutrient_action": round(float(nutrient_action), 2),
        "ph_action": round(float(ph_action), 2)
    }


def physical_safety_check(row):
    temperature = row[TEMP_COL]
    humidity = row["Humidity (%)"]
    tds = row["TDS Value (ppm)"]
    ph = row["pH Level"]
    growth_days = row["Growth Days"]
    water_level = row.get("Water Level (%)", None)

    blocking_alerts = []
    warning_alerts = []

    if temperature < -10 or temperature > 60:
        blocking_alerts.append("Temperature invalide : verifier le capteur.")
    elif temperature < 15 or temperature > 35:
        warning_alerts.append("Temperature defavorable pour la laitue.")

    if humidity < 0 or humidity > 100:
        blocking_alerts.append("Humidite invalide : verifier le capteur.")
    elif humidity < 40 or humidity > 90:
        warning_alerts.append("Humidite defavorable pour la culture.")

    if tds < 0 or tds > 2000:
        blocking_alerts.append("Valeur TDS invalide : verifier le capteur.")

    if ph < 0 or ph > 14:
        blocking_alerts.append("Valeur pH invalide : verifier le capteur.")

    if growth_days < 1 or growth_days > 60:
        blocking_alerts.append("Age de croissance invalide.")

    if water_level is not None:
        if water_level < 0 or water_level > 100:
            blocking_alerts.append("Niveau d'eau invalide : verifier le capteur ultrason.")
        elif water_level <= 10:
            blocking_alerts.append("Niveau d'eau critique : reservoir presque vide.")
        elif water_level <= 25:
            warning_alerts.append("Niveau d'eau faible : remplissage recommande.")

    return {
        "blocking": len(blocking_alerts) > 0,
        "warnings": warning_alerts,
        "blocking_alerts": blocking_alerts,
        "all_alerts": blocking_alerts + warning_alerts
    }


def collect_recommendations(fuzzy_decision, safety_check):
    recommendations = []

    if fuzzy_decision["tds_error"] < 0:
        recommendations.append({
            "type": "nutrients",
            "level": "warning",
            "title": "Nutriments insuffisants",
            "message": "Ajouter manuellement des nutriments a la solution."
        })

    elif fuzzy_decision["tds_error"] > 0:
        recommendations.append({
            "type": "water",
            "level": "warning",
            "title": "TDS trop eleve",
            "message": "Diluer manuellement avec de l'eau propre."
        })

    if fuzzy_decision["ph_error"] > 0:
        recommendations.append({
            "type": "ph",
            "level": "warning",
            "title": "pH trop eleve",
            "message": "Corriger manuellement avec une solution pH Down."
        })

    elif fuzzy_decision["ph_error"] < 0:
        recommendations.append({
            "type": "ph",
            "level": "warning",
            "title": "pH trop faible",
            "message": "Corriger manuellement avec une solution pH Up."
        })

    if len(recommendations) == 0:
        recommendations.append({
            "type": "normal",
            "level": "success",
            "title": "Etat normal",
            "message": "Aucune action necessaire."
        })

    return recommendations


def anomaly_severity(score):
    if score < -0.03:
        return "Critical"
    if score < -0.01:
        return "High"
    if score < 0:
        return "Medium"
    return "Low"


def build_user_response(final_decision):
    messages = {
        "Healthy": (
            "Etat normal.",
            "Aucune action necessaire."
        ),
        "Add Nutrients": (
            "Nutriments insuffisants.",
            "Ajouter manuellement des nutriments a la solution."
        ),
        "Reduce Nutrients": (
            "Concentration nutritive trop elevee.",
            "Diluer manuellement avec de l’eau propre"
        ),
        "Lower pH": (
            "pH trop eleve.",
            "Corriger manuellement le pH avec une solution pH Down."
        ),
        "Increase pH": (
            "pH trop faible.",
            "Corriger manuellement le pH avec une solution pH Up."
        ),
        "Safety Alert": (
            "Anomalie detectee.",
            "Verifier les mesures capteurs avant toute action automatique."
        ),
        "Sensor Alert": (
            "Alerte capteur.",
            "Verifier les capteurs avant de relancer la regulation automatique."
        )
    }

    return messages.get(
        final_decision,
        ("Etat non reconnu.", "Verifier le systeme.")
    )


def final_hybrid_decision(row):
    fuzzy_decision = fuzzy_agronomic_decision(row)
    safety_check = physical_safety_check(row)
    recommendations = collect_recommendations(fuzzy_decision, safety_check)

    if safety_check["blocking"]:
        user_message, user_action = build_user_response("Sensor Alert")

        return {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "final_decision": "Sensor Alert",
            "actuator_command": "NO_ACTION",
            "user_message": user_message,
            "user_action": user_action,
            "recommendations": recommendations,
            "climate_warnings": safety_check["warnings"],
            "blocking_alerts": safety_check["blocking_alerts"],
            "all_alerts": safety_check["all_alerts"],
            "anomaly": "Physical Safety Alert",
            "anomaly_score": None,
            "severity": "Critical",
            "fuzzy_diagnosis": fuzzy_decision["diagnosis"],
            **fuzzy_decision
        }

    input_data = pd.DataFrame([{
        TEMP_COL: row[TEMP_COL],
        "Humidity (%)": row["Humidity (%)"],
        "TDS Value (ppm)": row["TDS Value (ppm)"],
        "pH Level": row["pH Level"],
        "Growth Days": row["Growth Days"]
    }])

    input_data = input_data[FEATURES]
    input_scaled = scaler.transform(input_data)

    anomaly_prediction = iso_model.predict(input_scaled)[0]
    anomaly_score = iso_model.decision_function(input_scaled)[0]
    severity = anomaly_severity(anomaly_score)

    if anomaly_prediction == -1:
        final_decision = "Safety Alert"
        actuator_command = "NO_ACTION"
    else:
        final_decision = fuzzy_decision["diagnosis"]

        if final_decision == "Healthy":
            actuator_command = "NO_ACTION"
        elif final_decision == "Add Nutrients":
            actuator_command = "MANUAL_ADD_NUTRIENTS"
        elif final_decision == "Reduce Nutrients":
            actuator_command = "MANUAL_DILUTION_REQUIRED"
        elif final_decision == "Lower pH":
            actuator_command = "MANUAL_LOWER_PH"
        elif final_decision == "Increase pH":
            actuator_command = "MANUAL_INCREASE_PH"
        else:
            actuator_command = "NO_ACTION"

    user_message, user_action = build_user_response(final_decision)

    if safety_check["warnings"]:
        user_message = user_message + " Alerte climatique."

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "final_decision": final_decision,
        "actuator_command": actuator_command,
        "user_message": user_message,
        "user_action": user_action,
        "recommendations": recommendations,
        "climate_warnings": safety_check["warnings"],
        "blocking_alerts": safety_check["blocking_alerts"],
        "all_alerts": safety_check["all_alerts"],
        "anomaly": "Anomaly" if anomaly_prediction == -1 else "Normal",
        "anomaly_score": round(float(anomaly_score), 4),
        "severity": severity,
        "fuzzy_diagnosis": fuzzy_decision["diagnosis"],
        **fuzzy_decision
    }


def normalize_payload(data):
    required_any = {
        "temperature": ["temperature", "temp", "airTemp"],
        "humidity": ["humidity", "hum", "airHumidity"],
        "tds": ["tds", "TDS"],
        "ph": ["ph", "pH"]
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

    growth_days = data.get("growth_days", data.get("Growth Days", 14))
    water_level = data.get("water_level", data.get("waterLevel", None))

    return {
        "temperature": float(normalized["temperature"]),
        "humidity": float(normalized["humidity"]),
        "tds": float(normalized["tds"]),
        "ph": float(normalized["ph"]),
        "growth_days": int(growth_days),
        "water_level": None if water_level is None else float(water_level)
    }


def process_payload(data):
    payload = normalize_payload(data)

    row = pd.Series({
        TEMP_COL: payload["temperature"],
        "Humidity (%)": payload["humidity"],
        "TDS Value (ppm)": payload["tds"],
        "pH Level": payload["ph"],
        "Growth Days": payload["growth_days"],
        "Water Level (%)": payload["water_level"]
    })

    result = final_hybrid_decision(row)
    result["sensor_data"] = payload

    return result


@app.route("/", methods=["GET"])
def dashboard():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    global latest_result

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({
            "error": "JSON invalide ou manquant."
        }), 400

    try:
        result = process_payload(data)
    except Exception as exc:
        return jsonify({
            "error": str(exc)
        }), 400

    latest_result = result
    history.append(result)

    return jsonify(result)


@app.route("/api/sensor-data", methods=["POST"])
def sensor_data():
    return predict()


@app.route("/api/latest", methods=["GET"])
def api_latest():
    if latest_result is None:
        return jsonify({
            "status": "waiting",
            "message": "Aucune donnee recue pour le moment."
        })

    return jsonify(latest_result)


@app.route("/api/history", methods=["GET"])
def api_history():
    return jsonify(list(history))


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "running",
        "message": "Flask API is working"
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )