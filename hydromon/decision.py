"""Hybrid decision engine.

Combines fuzzy recommendation, physical safety checks and the existing
Isolation Forest anomaly detector.
"""
from datetime import datetime

import pandas as pd

from .fuzzy import fuzzy_agronomic_decision
from .ml import get_bundle
from .safety import (
    anomaly_severity,
    build_user_response,
    collect_recommendations,
    physical_safety_check,
)


def final_hybrid_decision(row):
    bundle = get_bundle()
    temp_col = bundle.temp_col
    features = bundle.features
    scaler = bundle.scaler
    iso_model = bundle.iso_model

    fuzzy_decision = fuzzy_agronomic_decision(row)
    safety_check = physical_safety_check(row, temp_col)
    recommendations = collect_recommendations(fuzzy_decision, safety_check)

    if safety_check["blocking"]:
        user_message, user_action = build_user_response("Sensor Alert")
        return {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "final_decision": "Sensor Alert",
            "fuzzy_recommendation": fuzzy_decision["fuzzy_recommendation"],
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
            **fuzzy_decision,
        }

    # Isolation Forest feature contract is preserved exactly.
    input_data = pd.DataFrame([{
        temp_col: row[temp_col],
        "Humidity (%)": row["Humidity (%)"],
        "TDS Value (ppm)": row["TDS Value (ppm)"],
        "pH Level": row["pH Level"],
        "Growth Days": row["Growth Days"],
    }])

    input_data = input_data[features]
    input_scaled = scaler.transform(input_data)

    anomaly_prediction = iso_model.predict(input_scaled)[0]
    anomaly_score = iso_model.decision_function(input_scaled)[0]
    severity = anomaly_severity(anomaly_score)

    if anomaly_prediction == -1:
        final_decision = "Safety Alert"
        actuator_command = "NO_ACTION"
    else:
        final_decision = fuzzy_decision["diagnosis"]
        actuator_command = "NO_ACTION"

    user_message, user_action = build_user_response(final_decision)
    if safety_check["warnings"]:
        user_message = user_message + " Alerte environnementale."

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "final_decision": final_decision,
        "fuzzy_recommendation": fuzzy_decision["fuzzy_recommendation"],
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
        **fuzzy_decision,
    }
