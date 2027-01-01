"""Organization-scoped, opt-in aggregate history. No frame images retained."""

import json, time, secrets
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import text
from intelligence import index, forecast, evaluate

TTL = 86400


def get_run(db, user, key, write=False):
    row = (
        db.execute(
            text("SELECT * FROM runs WHERE id=:id AND org=:org"), dict(user, id=key)
        )
        .mappings()
        .first()
    )
    if (
        not row
        or row["created"] < time.time() - TTL
        or (write and row["actor"] != user["name"])
    ):
        raise HTTPException(404, "Session unavailable")
    return row


def record(engine, user, key, result, restricted=False):
    now = time.time()
    score = index(result)
    result["index"] = score
    summary = dict(
        index=score,
        review=result["review"],
        count=result["count"],
        hazards=result["hazards"],
        restricted=bool(restricted and result["repeated_presence"]),
    )
    with engine.begin() as db:
        run = get_run(db, user, key, True)
        # Serialize writes to a session, including concurrent requests.
        db.execute(text("UPDATE runs SET label=label WHERE id=:id"), dict(id=key))
        last = db.execute(
            text(
                "SELECT created FROM observations WHERE run=:id ORDER BY created DESC LIMIT 1"
            ),
            dict(id=key),
        ).scalar()
        if last is not None and now - last < 1:
            return
        db.execute(
            text(
                "INSERT INTO observations(run,created,model,score,payload) VALUES(:id,:now,:model,:score,:payload)"
            ),
            dict(
                id=key,
                now=now,
                model=result["model"],
                score=score["score"],
                payload=json.dumps(summary),
            ),
        )
        kinds = []
        for item in result["hazards"] or []:
            if item["repeat"] or item["label"] == "possible fall":
                kinds.append(item["label"])
        if result["review"]["combined"]:
            kinds.append("combined")
        if summary["restricted"]:
            kinds.append("restricted")
        for kind in set(kinds):
            db.execute(
                text(
                    """INSERT INTO incidents(id,run,kind,created,updated,status,reason,version)
      VALUES(:incident,:run,:kind,:now,:now,'pending',:reason,1)
      ON CONFLICT(run,kind) DO UPDATE SET updated=excluded.updated
      WHERE incidents.status='pending'"""
                ),
                dict(
                    incident=secrets.token_hex(16),
                    run=key,
                    kind=kind,
                    now=now,
                    reason=json.dumps(result["review"]["reasons"]),
                ),
            )


class Run(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    kind: Literal["live", "replay"]
    station_id: int | None = None


class Decision(BaseModel):
    status: Literal["confirmed", "dismissed"]
    note: str = Field(min_length=1, max_length=500)
    version: int = Field(ge=1)


def attach(app, engine, identity, operator, audit):
    @app.post("/api/runs", status_code=201)
    def create(data: Run, user=Depends(operator)):
        if not data.label.strip():
            raise HTTPException(422, "Enter a session label")
        key = secrets.token_hex(16)
        with engine().begin() as db:
            if (
                data.station_id is not None
                and not db.execute(
                    text("SELECT id FROM stations WHERE id=:station_id AND org=:org"),
                    dict(user, station_id=data.station_id),
                ).scalar()
            ):
                raise HTTPException(404, "Station unavailable")
            db.execute(
                text(
                    "INSERT INTO runs(id,org,actor,label,kind,created,station_id) VALUES(:id,:org,:name,:label,:kind,:now,:station_id)"
                ),
                dict(
                    user,
                    id=key,
                    label=data.label.strip(),
                    kind=data.kind,
                    station_id=data.station_id,
                    now=time.time(),
                ),
            )
            audit(db, user, "Started analysis " + key)
        return dict(id=key)

    @app.get("/api/runs")
    def runs(user=Depends(identity)):
        purge(engine())
        with engine().connect() as db:
            return list(
                map(
                    dict,
                    db.execute(
                        text(
                            "SELECT * FROM runs WHERE org=:org AND created>:cutoff ORDER BY created DESC LIMIT 100"
                        ),
                        dict(user, cutoff=time.time() - TTL),
                    ).mappings(),
                )
            )

    @app.get("/api/runs/{key}")
    def detail(key: str, user=Depends(identity)):
        with engine().connect() as db:
            run = get_run(db, user, key)
            rows = list(
                map(
                    dict,
                    db.execute(
                        text(
                            "SELECT created,model,score,payload FROM observations WHERE run=:id ORDER BY created DESC,id DESC LIMIT 600"
                        ),
                        dict(id=key),
                    ).mappings(),
                )
            )[::-1]
            for p in rows:
                p["payload"] = json.loads(p["payload"])
            incidents = list(
                map(
                    dict,
                    db.execute(
                        text(
                            "SELECT * FROM incidents WHERE run=:id ORDER BY created DESC"
                        ),
                        dict(id=key),
                    ).mappings(),
                )
            )
            for incident in incidents:
                incident["reason"] = json.loads(incident["reason"])
        return dict(
            run=dict(run),
            points=rows,
            forecast=forecast(rows, time.time()) if run["kind"] == "live" else [],
            incidents=incidents,
        )

    @app.get("/api/runs/{key}/evaluation")
    def evaluation(key: str, user=Depends(identity)):
        data = detail(key, user)
        if data["run"]["kind"] != "live":
            raise HTTPException(422, "Evaluation requires a live session")
        return evaluate(data["points"])

    @app.patch("/api/incidents/{key}")
    def decide(key: str, data: Decision, user=Depends(operator)):
        if not data.note.strip():
            raise HTTPException(422, "Review note required")
        with engine().begin() as db:
            row = db.execute(
                text("SELECT run FROM incidents WHERE id=:id"), dict(id=key)
            ).scalar()
            if not row:
                raise HTTPException(404, "Incident unavailable")
            get_run(db, user, row)
            updated = db.execute(
                text(
                    """UPDATE incidents SET status=:status,note=:note,reviewer=:name,version=version+1
    WHERE id=:id AND status='pending' AND version=:version"""
                ),
                dict(
                    user,
                    id=key,
                    status=data.status,
                    version=data.version,
                    note=data.note.strip(),
                ),
            )
            if not updated.rowcount:
                raise HTTPException(409, "Incident already reviewed")
            audit(db, user, "Reviewed incident " + key + " " + data.status)
        return {"status": data.status}


def purge(engine):
    with engine.begin() as db:
        cutoff = time.time() - TTL
        for table in ("observations", "incidents"):
            db.execute(
                text(
                    f"DELETE FROM {table} WHERE run IN (SELECT id FROM runs WHERE created<=:cutoff)"
                ),
                dict(cutoff=cutoff),
            )
        db.execute(text("DELETE FROM runs WHERE created<=:cutoff"), dict(cutoff=cutoff))
