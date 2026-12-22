"""Access for other devices on the home Wi-Fi"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "settings", sa.Column("wifi_access", sa.String(10), nullable=False, server_default="closed")
    )
    op.add_column("settings", sa.Column("pin_hash", sa.String(200)))
    op.add_column("settings", sa.Column("access_token", sa.String(64)))


def downgrade() -> None:
    op.drop_column("settings", "access_token")
    op.drop_column("settings", "pin_hash")
    op.drop_column("settings", "wifi_access")
