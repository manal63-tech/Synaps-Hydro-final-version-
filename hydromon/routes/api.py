"""JSON API routes."""
import csv
import io
from datetime import datetime

from flask import Blueprint, Response, current_app, jsonify, request

from ..automation import get_automation_payload, set_led_mode
from ..db_models import Reading
from ..settings import compute_dap, get_planting_date, set_planting_date
from ..services import get_history, get_latest, process_payload, save_reading

api_bp = Blueprint("api", __name__)


@api_bp.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "JSON invalide ou manquant."}), 400

    try:
        result = process_payload(data)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    save_reading(result)
    return jsonify(result)


@api_bp.route("/api/sensor-data", methods=["POST"])
def sensor_data():
    return predict()


@api_bp.route("/api/latest", methods=["GET"])
def api_latest():
    latest_result = get_latest()
    if latest_result is None:
        return jsonify({
            "status": "waiting",
            "message": "Aucune donnee recue pour le moment.",
            "system": system_payload(),
            "automation": get_automation_payload(),
        })
    latest_result["automation"] = get_automation_payload()
    return jsonify(latest_result)


@api_bp.route("/api/history", methods=["GET"])
def api_history():
    return jsonify(get_history())


@api_bp.route("/api/export.csv", methods=["GET"])
def api_export_csv():
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "timestamp",
        "planting_date",
        "dap",
        "temperature_inside",
        "humidity_inside",
        "temperature_outside",
        "humidity_outside",
        "water_temperature",
        "water_level",
        "ph",
        "tds",
        "isolation_forest_result",
        "anomaly_score",
        "severity",
        "fuzzy_recommendation",
        "final_decision",
        "led_status",
        "led_mode",
    ])

    rows = Reading.query.order_by(Reading.created_at.asc()).all()
    for row in rows:
        writer.writerow([
            row.created_at.isoformat(sep=" ", timespec="seconds"),
            row.planting_date,
            row.dap,
            row.temperature,
            row.humidity,
            row.temperature_outside,
            row.humidity_outside,
            row.water_temperature,
            row.water_level,
            row.ph,
            row.tds,
            row.anomaly,
            row.anomaly_score,
            row.severity,
            row.fuzzy_recommendation,
            row.final_decision,
            row.led_status,
            row.led_mode,
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=hydroponic_data.csv"},
    )


@api_bp.route("/api/system", methods=["GET"])
def api_system():
    return jsonify(system_payload())


@api_bp.route("/api/planting-date", methods=["POST"])
def api_set_planting_date():
    data = request.get_json(silent=True) or {}
    value = data.get("planting_date")

    if not value:
        return jsonify({"error": "planting_date est obligatoire. Format: YYYY-MM-DD"}), 400

    try:
        parsed = set_planting_date(value)
    except ValueError:
        return jsonify({"error": "Date invalide. Format attendu: YYYY-MM-DD"}), 400

    return jsonify({
        "planting_date": parsed.isoformat(),
        "dap": compute_dap(),
        "system": system_payload(),
    })


@api_bp.route("/api/automation", methods=["GET"])
def api_automation():
    return jsonify(get_automation_payload())


@api_bp.route("/api/automation/led", methods=["POST"])
def api_led_control():
    data = request.get_json(silent=True) or {}
    command = data.get("command", data.get("mode"))
    try:
        payload = set_led_mode(command)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(payload)


@api_bp.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "running", "message": "Flask API is working"})


def system_payload():
    return {
        "current_date": datetime.now().date().isoformat(),
        "current_time": datetime.now().strftime("%H:%M:%S"),
        "planting_date": get_planting_date().isoformat(),
        "dap": compute_dap(),
        "led_on_hour": current_app.config["LED_ON_HOUR"],
        "led_off_hour": current_app.config["LED_OFF_HOUR"],
    }
