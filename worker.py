"""Independent worker for preflight checks. No video leaves the browser."""

import os
from celery import Celery
from sqlalchemy import create_engine, text

url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
queue = Celery("command", broker=url, backend=url)
queue.conf.update(result_expires=600, accept_content=["json"])


@queue.task
def preflight():
    engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///command.sqlite"))
    try:
        with engine.connect() as db:
            version = db.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            geo = (
                db.execute(text("SELECT PostGIS_Version()")).scalar_one()
                if engine.dialect.name == "postgresql"
                else None
            )
            return {"migration": version, "postgis": geo}
    finally:
        engine.dispose()
