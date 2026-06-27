"""LED automation state returned to the ESP32.

Only the grow LED is controllable. Pumps and fans are intentionally considered
always ON for this project phase.
"""
from datetime import datetime

from flask import current_app


_led_mode = "auto"  # auto, manual
_manual_led_state = False


def _scheduled_led_state(now=None):
    now = now or datetime.now()
    on_hour = current_app.config["LED_ON_HOUR"]
    off_hour = current_app.config["LED_OFF_HOUR"]
    hour = now.hour

    if on_hour < off_hour:
        return on_hour <= hour < off_hour
    return hour >= on_hour or hour < off_hour


def get_led_state():
    if _led_mode == "manual":
        return _manual_led_state
    return _scheduled_led_state()


def get_automation_payload():
    return {
        "led_mode": _led_mode,
        "led_state": get_led_state(),
        "led_on_hour": current_app.config["LED_ON_HOUR"],
        "led_off_hour": current_app.config["LED_OFF_HOUR"],
    }


def set_led_mode(command):
    """Accept dashboard commands: auto, on, off."""
    global _led_mode, _manual_led_state

    command = (command or "").lower()

    if command == "auto":
        _led_mode = "auto"
    elif command == "on":
        _led_mode = "manual"
        _manual_led_state = True
    elif command == "off":
        _led_mode = "manual"
        _manual_led_state = False
    else:
        raise ValueError("Commande LED invalide. Utiliser: auto, on ou off.")

    return get_automation_payload()
