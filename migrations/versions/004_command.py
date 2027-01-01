"""Add station provenance and controlled test alerts."""

from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"


def upgrade():
    op.add_column("runs", sa.Column("station_id", sa.Integer))
    op.create_table(
        "alerts",
        sa.Column("id", sa.Text, primary_key=True),
        *[
            sa.Column(k, sa.Text, nullable=False)
            for k in ("org", "event", "zone", "author", "status", "messages")
        ],
        sa.Column("incident", sa.Text),
        sa.Column("reviewer", sa.Text),
        *[
            sa.Column(k, sa.Float, nullable=False)
            for k in ("lat", "lon", "radius", "created", "duration")
        ],
        sa.Column("published", sa.Float),
        sa.Column("expires", sa.Float),
        sa.Column("version", sa.Integer, nullable=False)
    )
    op.create_index("alerts_active", "alerts", ["org", "status", "expires"])


def downgrade():
    op.drop_table("alerts")
    op.drop_column("runs", "station_id")
