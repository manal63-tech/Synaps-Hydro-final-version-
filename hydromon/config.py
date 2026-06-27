"""Application configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base configuration, overridable via environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'hydromon.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MODEL_DIR = Path(os.environ.get("MODEL_DIR", BASE_DIR / "models"))
    MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "300"))

    # User-provided first planting day. Format: YYYY-MM-DD.
    PLANTING_DATE = os.environ.get("PLANTING_DATE", "2026-06-26")

    # Grow LED photoperiod: 16 h ON / 8 h OFF.
    LED_ON_HOUR = int(os.environ.get("LED_ON_HOUR", "6"))
    LED_OFF_HOUR = int(os.environ.get("LED_OFF_HOUR", "22"))
