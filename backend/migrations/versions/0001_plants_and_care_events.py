"""Plants and care events"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plants",
        sa.Column("id", sa.String(8), primary_key=True),
        sa.Column("common_name", sa.String(120), nullable=False),
        sa.Column("nickname", sa.String(80)),
        sa.Column("scientific_name", sa.String(120)),
        sa.Column("identification_confidence", sa.String(20), nullable=False),
        sa.Column("location", sa.String(120)),
        sa.Column("photo_path", sa.String(120)),
        sa.Column("drainage_type", sa.String(20), nullable=False),
        sa.Column("typical_min_days", sa.Integer, nullable=False),
        sa.Column("typical_max_days", sa.Integer, nullable=False),
        sa.Column("check_interval_days", sa.Integer, nullable=False),
        sa.Column("moisture_rule", sa.String(300), nullable=False),
        sa.Column("seasonal_notes", sa.Text),
        sa.Column("next_check_at", sa.DateTime),
        sa.Column("archived_at", sa.DateTime),
        sa.CheckConstraint("check_interval_days BETWEEN 1 AND 90", name="ck_plants_interval"),
        sa.CheckConstraint(
            "typical_min_days >= 1 AND typical_max_days >= typical_min_days",
            name="ck_plants_typical_range",
        ),
    )
    op.create_index("ix_plants_next_check_at", "plants", ["next_check_at"])

    op.create_table(
        "care_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("plant_id", sa.String(8), sa.ForeignKey("plants.id"), nullable=False),
        sa.Column("event_type", sa.String(20), nullable=False),
        sa.Column("occurred_at", sa.DateTime, nullable=False),
        sa.Column("moisture_observation", sa.String(20)),
        sa.Column("volume_ml", sa.Integer),
        sa.Column("notes", sa.Text),
        sa.Column("previous_next_check_at", sa.DateTime),
        sa.Column("request_id", sa.String(64), nullable=False, unique=True),
        sa.CheckConstraint(
            "event_type IN ('watered', 'moist', 'snoozed', 'baseline_check')",
            name="ck_care_events_type",
        ),
    )
    op.create_index("ix_care_events_plant_time", "care_events", ["plant_id", "occurred_at"])


def downgrade() -> None:
    op.drop_table("care_events")
    op.drop_table("plants")
