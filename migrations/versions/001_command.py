"""Preserve legacy single-workspace records. Invalidate old sessions."""

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None


def upgrade():
    db = op.get_bind()
    legacy = "users" in sa.inspect(db).get_table_names()
    if db.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    if legacy:
        for name in ("users", "stations", "sessions"):
            op.rename_table(name, "legacy_" + name)
    op.create_table("organizations", sa.Column("name", sa.Text, primary_key=True))
    op.create_table(
        "users",
        sa.Column("name", sa.Text, primary_key=True),
        sa.Column("org", sa.Text, sa.ForeignKey("organizations.name"), nullable=False),
        sa.Column("salt", sa.LargeBinary, nullable=False),
        sa.Column("digest", sa.LargeBinary, nullable=False),
        sa.Column("role", sa.Text, nullable=False),
        sa.CheckConstraint("role IN ('viewer','operator','admin')"),
    )
    op.create_table(
        "sessions",
        sa.Column("token", sa.Text, primary_key=True),
        sa.Column("name", sa.Text, sa.ForeignKey("users.name")),
        sa.Column("expiry", sa.Float),
    )
    op.create_table(
        "stations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("org", sa.Text, sa.ForeignKey("organizations.name"), nullable=False),
        *[
            sa.Column(k, sa.Text, nullable=False)
            for k in ("event", "zone", "camera", "author")
        ],
        sa.UniqueConstraint("org", "event", "zone", "camera")
    )
    op.create_table(
        "audit",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("org", sa.Text),
        sa.Column("actor", sa.Text),
        sa.Column("action", sa.Text),
        sa.Column("created", sa.Float),
    )
    if legacy:
        op.execute("INSERT INTO organizations VALUES ('Default')")
        op.execute(
            "INSERT INTO users SELECT name,'Default',salt,digest,role FROM legacy_users"
        )
        op.execute(
            "INSERT INTO stations SELECT id,'Default',event,zone,camera,author FROM legacy_stations"
        )
        for name in ("sessions", "stations", "users"):
            op.drop_table("legacy_" + name)


def downgrade():
    raise RuntimeError(
        "Restore a pre-upgrade backup to avoid losing workspace boundaries"
    )
