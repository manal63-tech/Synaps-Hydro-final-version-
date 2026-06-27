"""Physical safety checks and user-facing recommendations."""


def physical_safety_check(row, temp_col):
    temperature = row[temp_col]
    humidity = row["Humidity (%)"]
    temperature_outside = row.get("Temperature Outside (C)", None)
    humidity_outside = row.get("Humidity Outside (%)", None)
    water_temperature = row.get("Water Temperature (C)", None)
    water_level = row.get("Water Level (%)", None)
    tds = row["TDS Value (ppm)"]
    ph = row["pH Level"]
    dap = row["DAP"]

    blocking_alerts = []
    warning_alerts = []

    if temperature == -999:
        blocking_alerts.append("Capteur DHT22 interieur non disponible.")
    elif temperature < -10 or temperature > 60:
        blocking_alerts.append("Temperature interieure invalide.")
    elif temperature < 15 or temperature > 35:
        warning_alerts.append("Temperature interieure defavorable pour la laitue.")

    if humidity == -999:
        blocking_alerts.append("Humidite interieure non disponible.")
    elif humidity < 0 or humidity > 100:
        blocking_alerts.append("Humidite interieure invalide.")
    elif humidity < 40 or humidity > 90:
        warning_alerts.append("Humidite interieure defavorable.")

    if temperature_outside is not None:
        if temperature_outside == -999:
            warning_alerts.append("Capteur temperature exterieure non disponible.")
        elif temperature_outside < -20 or temperature_outside > 60:
            warning_alerts.append("Temperature exterieure anormale.")

    if humidity_outside is not None:
        if humidity_outside == -999:
            warning_alerts.append("Capteur humidite exterieure non disponible.")
        elif humidity_outside < 0 or humidity_outside > 100:
            warning_alerts.append("Humidite exterieure invalide.")

    if water_temperature is not None:
        if water_temperature == -999:
            blocking_alerts.append("Capteur DS18B20 non detecte.")
        elif water_temperature < 0 or water_temperature > 45:
            blocking_alerts.append("Temperature eau invalide.")
        elif water_temperature < 15 or water_temperature > 28:
            warning_alerts.append("Temperature eau hors zone optimale.")

    if water_level is not None:
        if water_level < 0 or water_level > 100:
            blocking_alerts.append("Niveau d'eau invalide.")
        elif water_level <= 10:
            blocking_alerts.append("Niveau d'eau critique.")
        elif water_level <= 25:
            warning_alerts.append("Niveau d'eau faible.")

    if tds < 0 or tds > 2000:
        blocking_alerts.append("Valeur TDS invalide.")

    if ph < 0 or ph > 14:
        blocking_alerts.append("Valeur pH invalide.")

    if dap < 1 or dap > 120:
        warning_alerts.append("DAP hors plage attendue pour laitue NFT.")

    return {
        "blocking": len(blocking_alerts) > 0,
        "warnings": warning_alerts,
        "blocking_alerts": blocking_alerts,
        "all_alerts": blocking_alerts + warning_alerts,
    }


def collect_recommendations(fuzzy_decision, safety_check):
    recommendations = []
    diagnosis = fuzzy_decision["diagnosis"]

    messages = {
        "Healthy Conditions": ("normal", "Etat normal", "Conditions hydroponiques correctes."),
        "Adjust pH": ("ph", "Ajuster le pH", "Verifier et corriger le pH manuellement."),
        "Add Nutrient Solution": ("nutrients", "Ajouter solution nutritive", "TDS insuffisant probable."),
        "Monitor Water Temperature": ("water_temp", "Surveiller temperature eau", "Verifier temperature de la solution nutritive."),
        "Increase Ventilation": ("climate", "Augmenter ventilation", "Temperature ou humidite interieure elevee."),
        "Check Sensors": ("sensor", "Verifier capteurs", "Mesures incoherentes ou niveau critique."),
    }

    rec_type, title, message = messages.get(
        diagnosis,
        ("unknown", "Etat non reconnu", "Verifier le systeme."),
    )

    recommendations.append({
        "type": rec_type,
        "level": "success" if diagnosis == "Healthy Conditions" else "warning",
        "title": title,
        "message": message,
    })

    for alert in safety_check["warnings"]:
        recommendations.append({
            "type": "safety_warning",
            "level": "warning",
            "title": "Alerte securite",
            "message": alert,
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
        "Healthy Conditions": ("Conditions normales.", "Aucune correction necessaire."),
        "Adjust pH": ("pH hors zone optimale.", "Corriger le pH manuellement."),
        "Add Nutrient Solution": ("Solution nutritive probablement faible.", "Ajouter nutriments manuellement."),
        "Monitor Water Temperature": ("Temperature eau a surveiller.", "Verifier temperature solution et oxygene dissous."),
        "Increase Ventilation": ("Climat interieur defavorable.", "Augmenter ou verifier la ventilation."),
        "Check Sensors": ("Mesures incoherentes.", "Verifier capteurs et niveau d'eau."),
        "Safety Alert": ("Anomalie detectee.", "Verifier les mesures avant action."),
        "Sensor Alert": ("Alerte capteur.", "Verifier les capteurs avant regulation."),
    }
    return messages.get(final_decision, ("Etat non reconnu.", "Verifier le systeme."))
