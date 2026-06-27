"""Database models."""
from datetime import datetime

from .extensions import db


class Reading(db.Model):
    """A single sensor reading and decision snapshot."""

    __tablename__ = "readings"

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    planting_date = db.Column(db.String(16), nullable=True)
    dap = db.Column(db.Integer, nullable=True, index=True)
    growth_days = db.Column(db.Integer, nullable=False)

    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    temperature_outside = db.Column(db.Float, nullable=True)
    humidity_outside = db.Column(db.Float, nullable=True)
    water_temperature = db.Column(db.Float, nullable=True)
    water_level = db.Column(db.Float, nullable=True)
    tds = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)

    led_status = db.Column(db.Boolean, nullable=True)
    led_mode = db.Column(db.String(32), nullable=True)
    pump_status = db.Column(db.Boolean, nullable=True)
    fan_status = db.Column(db.Boolean, nullable=True)

    final_decision = db.Column(db.String(64), nullable=False)
    fuzzy_recommendation = db.Column(db.String(96), nullable=True)
    actuator_command = db.Column(db.String(64), nullable=False)
    anomaly = db.Column(db.String(64), nullable=True)
    anomaly_score = db.Column(db.Float, nullable=True)
    severity = db.Column(db.String(32), nullable=True)

    result_json = db.Column(db.Text, nullable=False)

    def __repr__(self):
        return f"<Reading {self.id} DAP={self.dap} {self.final_decision}>"


class AppSetting(db.Model):
    """Simple key/value settings persisted in the database."""

    __tablename__ = "app_settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
