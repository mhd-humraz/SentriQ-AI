from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"


def upgrade():
    op.create_table(
        "zones",
        sa.Column("id", sa.Integer, primary_key=True),
        *[sa.Column(k, sa.Text, nullable=False) for k in ("org", "event", "zone")],
        sa.Column("lat", sa.Float),
        sa.Column("lon", sa.Float),
        sa.Column("radius", sa.Float),
        sa.UniqueConstraint("org", "event", "zone")
    )
    op.execute(
        "INSERT INTO zones(org,event,zone) SELECT DISTINCT org,event,zone FROM stations"
    )
    op.create_table(
        "clips",
        sa.Column("id", sa.Text, primary_key=True),
        *[sa.Column(k, sa.Text, nullable=False) for k in ("org", "author", "title")],
        sa.Column("created", sa.Float, nullable=False)
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "ALTER TABLE zones ADD COLUMN center geography(Point,4326) GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lon, lat),4326)::geography) STORED"
        )
        op.execute("CREATE INDEX zone_center ON zones USING gist(center)")


def downgrade():
    op.drop_table("clips")
    op.drop_table("zones")
