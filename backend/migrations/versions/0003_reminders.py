"""Settings and reminder batches"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    settings = op.create_table(
        "settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("timezone", sa.String(40), nullable=False),
        sa.Column("reminder_time", sa.String(5), nullable=False),
        sa.Column("notifications_enabled", sa.Boolean, nullable=False),
        sa.CheckConstraint("id = 1", name="ck_settings_one_row"),
    )
    op.bulk_insert(
        settings,
        [
            {
                "id": 1,
                "timezone": "Asia/Kolkata",
                "reminder_time": "08:30",
                "notifications_enabled": True,
            }
        ],
    )
    op.create_table(
        "reminder_batches",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("batch_key", sa.String(80), nullable=False, unique=True),
        sa.Column("local_date", sa.Date, nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("due_at", sa.DateTime, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("claimed_at", sa.DateTime),
        sa.Column("delivered_at", sa.DateTime),
        sa.CheckConstraint("kind IN ('daily', 'snooze')", name="ck_reminder_batches_kind"),
    )
    op.create_index("ix_reminder_batches_status", "reminder_batches", ["status"])


def downgrade() -> None:
    op.drop_table("reminder_batches")
    op.drop_table("settings")
