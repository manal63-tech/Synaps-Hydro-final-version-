"""Persistent application settings."""
from datetime import date

from flask import current_app

from .db_models import AppSetting
from .extensions import db


PLANTING_DATE_KEY = "planting_date"


def default_planting_date():
    return date.fromisoformat(current_app.config["PLANTING_DATE"])


def get_planting_date():
    """Return planting date from DB, falling back to Config.PLANTING_DATE."""
    try:
        setting = db.session.get(AppSetting, PLANTING_DATE_KEY)
    except Exception:
        return default_planting_date()

    if setting is None:
        return default_planting_date()

    try:
        return date.fromisoformat(setting.value)
    except ValueError:
        return default_planting_date()


def set_planting_date(value):
    """Persist planting date. Expected format: YYYY-MM-DD."""
    parsed = date.fromisoformat(value)
    setting = db.session.get(AppSetting, PLANTING_DATE_KEY)

    if setting is None:
        setting = AppSetting(key=PLANTING_DATE_KEY, value=parsed.isoformat())
        db.session.add(setting)
    else:
        setting.value = parsed.isoformat()

    db.session.commit()
    return parsed


def compute_dap():
    """Days After Planting. Planting date itself is Day 1."""
    return max((date.today() - get_planting_date()).days + 1, 0)
