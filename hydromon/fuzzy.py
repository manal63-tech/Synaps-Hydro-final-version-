"""Fuzzy agronomic recommendation system without growth stages."""


def trapezoid(x, a, b, c, d):
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if a <= x < b:
        return 1.0 if b == a else (x - a) / (b - a)
    if c < x <= d:
        return 1.0 if d == c else (d - x) / (d - c)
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


def weighted_score(rules, outputs):
    numerator = 0.0
    denominator = 0.0
    for name, activation in rules.items():
        numerator += activation * outputs[name]
        denominator += activation
    return 0.0 if denominator == 0 else numerator / denominator


def ph_action_score(ph):
    rules = {
        "low_big": trapezoid(ph, 0, 0, 5.0, 5.4),
        "low_small": triangle(ph, 5.2, 5.5, 5.8),
        "ok": trapezoid(ph, 5.6, 5.8, 6.3, 6.5),
        "high_small": triangle(ph, 6.3, 6.6, 6.9),
        "high_big": trapezoid(ph, 6.7, 7.1, 14, 14),
    }
    outputs = {
        "low_big": 80,
        "low_small": 35,
        "ok": 0,
        "high_small": -35,
        "high_big": -80,
    }
    return weighted_score(rules, outputs)


def nutrient_action_score(tds):
    rules = {
        "low_big": trapezoid(tds, 0, 0, 250, 400),
        "low_small": triangle(tds, 350, 500, 650),
        "ok": trapezoid(tds, 550, 650, 850, 950),
        "high_small": triangle(tds, 850, 1000, 1150),
        "high_big": trapezoid(tds, 1050, 1250, 2000, 2000),
    }
    outputs = {
        "low_big": 85,
        "low_small": 40,
        "ok": 0,
        "high_small": -40,
        "high_big": -85,
    }
    return weighted_score(rules, outputs)


def ventilation_score(temperature, humidity):
    temp_pressure = max(
        triangle(temperature, 27, 31, 35),
        trapezoid(temperature, 33, 36, 60, 60),
    )
    humidity_pressure = max(
        triangle(humidity, 75, 85, 95),
        trapezoid(humidity, 90, 95, 100, 100),
    )
    return max(temp_pressure, humidity_pressure) * 100


def water_temperature_score(water_temperature):
    if water_temperature is None:
        return 0.0
    cold = max(
        trapezoid(water_temperature, -10, -10, 8, 15),
        triangle(water_temperature, 10, 14, 18),
    )
    hot = max(
        triangle(water_temperature, 26, 30, 34),
        trapezoid(water_temperature, 32, 36, 45, 45),
    )
    return max(cold, hot) * 100


def fuzzy_agronomic_decision(row):
    ph = row["pH Level"]
    tds = row["TDS Value (ppm)"]
    temperature = row[row.get("Temperature Column", "Temperature (C)")]
    humidity = row["Humidity (%)"]
    water_temperature = row.get("Water Temperature (C)", None)
    dap = row["DAP"]
    water_level = row.get("Water Level (%)", None)

    ph_action = ph_action_score(ph)
    nutrient_action = nutrient_action_score(tds)
    ventilation_action = ventilation_score(temperature, humidity)
    water_temp_action = water_temperature_score(water_temperature)

    sensor_risk = 0
    if water_level is not None and water_level <= 10:
        sensor_risk = 100
    elif ph < 0 or ph > 14 or tds < 0 or tds > 2000:
        sensor_risk = 100

    scores = {
        "Adjust pH": abs(ph_action),
        "Add Nutrient Solution": max(nutrient_action, 0),
        "Monitor Water Temperature": water_temp_action,
        "Increase Ventilation": ventilation_action,
        "Check Sensors": sensor_risk,
    }

    recommendation = max(scores, key=scores.get)
    confidence = scores[recommendation]

    if confidence < 25:
        recommendation = "Healthy Conditions"

    return {
        "diagnosis": recommendation,
        "fuzzy_recommendation": recommendation,
        "dap": int(dap),
        "ph_action": round(float(ph_action), 2),
        "nutrient_action": round(float(nutrient_action), 2),
        "ventilation_action": round(float(ventilation_action), 2),
        "water_temperature_action": round(float(water_temp_action), 2),
        "ph_error": round(float(ph_action), 2),
        "tds_error": round(float(nutrient_action), 2),
        "confidence": round(float(confidence), 2),
    }
