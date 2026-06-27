"""add dap led and extended sensor fields

Revision ID: dap_led_sensor_fields
Revises: 76ce9f34d9d8
Create Date: 2026-06-26
"""
from alembic import op
import sqlalchemy as sa


revision = "dap_led_sensor_fields"
down_revision = "76ce9f34d9d8"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("readings") as batch_op:
        batch_op.add_column(sa.Column("planting_date", sa.String(length=16), nullable=True))
        batch_op.add_column(sa.Column("dap", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("temperature_outside", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("humidity_outside", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("water_temperature", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("led_status", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("led_mode", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("pump_status", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("fan_status", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("fuzzy_recommendation", sa.String(length=96), nullable=True))
        batch_op.create_index("ix_readings_dap", ["dap"])


def downgrade():
    with op.batch_alter_table("readings") as batch_op:
        batch_op.drop_index("ix_readings_dap")
        batch_op.drop_column("fuzzy_recommendation")
        batch_op.drop_column("fan_status")
        batch_op.drop_column("pump_status")
        batch_op.drop_column("led_mode")
        batch_op.drop_column("led_status")
        batch_op.drop_column("water_temperature")
        batch_op.drop_column("humidity_outside")
        batch_op.drop_column("temperature_outside")
        batch_op.drop_column("dap")
        batch_op.drop_column("planting_date")
