"""add app settings

Revision ID: app_settings
Revises: dap_led_sensor_fields
Create Date: 2026-06-27
"""
from alembic import op
import sqlalchemy as sa


revision = "app_settings"
down_revision = "dap_led_sensor_fields"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", sa.String(length=255), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )


def downgrade():
    op.drop_table("app_settings")
