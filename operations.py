"""Internal operations and human-approved test alerts."""

import json, secrets, time
from drill_delivery import deliver
from typing import Literal
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import text
from history import TTL


class Message(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    en: str = Field(min_length=1, max_length=500)
    ml: str = Field(min_length=1, max_length=500)
    hi: str = Field(min_length=1, max_length=500)


class Draft(BaseModel):
    zone_id: int
    incident: str | None = None
    duration: int = Field(ge=1, le=60)
    messages: Message


class Action(BaseModel):
    action: Literal["publish", "cancel"]
    version: int = Field(ge=1)


def attach(app, engine, identity, operator, audit):
    def admin(user=Depends(identity)):
        if user["role"] != "admin":
            raise HTTPException(403, "Administrator approval required")
        return user

    @app.get("/api/operations")
    def dashboard(user=Depends(identity)):
        now = time.time()
        with engine().connect() as db:
            zones = list(
                map(
                    dict,
                    db.execute(
                        text(
                            "SELECT id,event,zone,lat,lon,radius FROM zones WHERE org=:org ORDER BY event,zone"
                        ),
                        user,
                    ).mappings(),
                )
            )
            # Most recent sample per station. No cross-camera summation.
            stations = list(
                map(
                    dict,
                    db.execute(
                        text(
                            """SELECT s.id,s.event,s.zone,s.camera,r.id AS run,r.label,r.kind,o.created,o.model,o.score,o.payload
      FROM stations s LEFT JOIN runs r ON r.id=(SELECT r2.id FROM runs r2 WHERE r2.station_id=s.id AND r2.org=s.org AND r2.created>:cutoff ORDER BY r2.created DESC LIMIT 1)
      LEFT JOIN observations o ON o.id=(SELECT o2.id FROM observations o2 WHERE o2.run=r.id ORDER BY o2.created DESC,o2.id DESC LIMIT 1)
      WHERE s.org=:org ORDER BY s.event,s.zone,s.camera"""
                        ),
                        dict(user, cutoff=now - TTL),
                    ).mappings(),
                )
            )
            for s in stations:
                p = json.loads(s.pop("payload") or "{}")
                s["fresh"] = bool(
                    s["kind"] == "live"
                    and s["created"] is not None
                    and now - s["created"] <= 8
                )
                s["count"] = p.get("count") if s["fresh"] else None
                s["score"] = s["score"] if s["fresh"] else None
                s["review"] = p.get("review") if s["fresh"] else None
            incidents = list(
                map(
                    dict,
                    db.execute(
                        text(
                            """SELECT i.id,i.kind,i.status,i.created,i.updated,i.note,r.label,r.station_id,r.kind AS source_kind
     FROM incidents i JOIN runs r ON i.run=r.id WHERE r.org=:org AND r.created>:cutoff ORDER BY i.created DESC LIMIT 100"""
                        ),
                        dict(user, cutoff=now - TTL),
                    ).mappings(),
                )
            )
            alerts = list(
                map(
                    dict,
                    db.execute(
                        text(
                            "SELECT * FROM alerts WHERE org=:org ORDER BY created DESC LIMIT 100"
                        ),
                        user,
                    ).mappings(),
                )
            )
            for a in alerts:
                a["messages"] = json.loads(a["messages"])
                if a["status"] == "published" and a["expires"] <= now:
                    a["status"] = "expired"
            audits = (
                list(
                    map(
                        dict,
                        db.execute(
                            text(
                                "SELECT actor,action,created FROM audit WHERE org=:org ORDER BY created DESC LIMIT 100"
                            ),
                            user,
                        ).mappings(),
                    )
                )
                if user["role"] == "admin"
                else []
            )
        return dict(
            zones=zones,
            stations=stations,
            incidents=incidents,
            alerts=alerts,
            audit=audits,
            generated=now,
        )

    @app.post("/api/alerts", status_code=201)
    def draft(data: Draft, user=Depends(operator)):
        now = time.time()
        key = secrets.token_hex(16)
        with engine().begin() as db:
            zone = (
                db.execute(
                    text(
                        "SELECT event,zone,lat,lon,radius FROM zones WHERE id=:id AND org=:org"
                    ),
                    dict(user, id=data.zone_id),
                )
                .mappings()
                .first()
            )
            if (
                not zone
                or zone["lat"] is None
                or zone["lon"] is None
                or not zone["radius"]
            ):
                raise HTTPException(422, "Configure a geographic zone first")
            if data.incident:
                found = db.execute(
                    text(
                        """SELECT i.id FROM incidents i JOIN runs r ON r.id=i.run JOIN stations s ON s.id=r.station_id AND s.org=r.org
     WHERE i.id=:incident AND i.status='confirmed' AND r.org=:org AND r.created>:cutoff AND s.event=:event AND s.zone=:zone"""
                    ),
                    dict(
                        user,
                        incident=data.incident,
                        cutoff=now - TTL,
                        event=zone["event"],
                        zone=zone["zone"],
                    ),
                ).scalar()
                if not found:
                    raise HTTPException(
                        422, "Select a confirmed observation in this zone"
                    )
            db.execute(
                text(
                    """INSERT INTO alerts(id,org,event,zone,author,status,messages,incident,lat,lon,radius,created,duration,version)
    VALUES(:id,:org,:event,:zone,:name,'draft',:messages,:incident,:lat,:lon,:radius,:now,:duration,1)"""
                ),
                dict(
                    user,
                    **zone,
                    id=key,
                    messages=data.messages.model_dump_json(),
                    incident=data.incident,
                    now=now,
                    duration=data.duration
                ),
            )
            audit(db, user, "Created drill alert " + key)
        return dict(id=key)

    @app.patch("/api/alerts/{key}")
    def decide(key: str, data: Action, user=Depends(admin)):
        now = time.time()
        with engine().begin() as db:
            a = (
                db.execute(
                    text("SELECT * FROM alerts WHERE id=:id AND org=:org"),
                    dict(user, id=key),
                )
                .mappings()
                .first()
            )
            if not a:
                raise HTTPException(404, "Alert unavailable")
            if data.action == "publish":
                status = "published"
                query = "UPDATE alerts SET status='published',reviewer=:name,published=:now,expires=:expiry,version=version+1 WHERE id=:id AND org=:org AND status='draft' AND version=:version"
            else:
                status = "cancelled"
                query = "UPDATE alerts SET status='cancelled',reviewer=:name,version=version+1 WHERE id=:id AND org=:org AND status IN ('draft','published') AND version=:version"
            if not db.execute(
                text(query),
                dict(
                    user,
                    id=key,
                    now=now,
                    expiry=now + a["duration"] * 60,
                    version=data.version,
                ),
            ).rowcount:
                raise HTTPException(409, "Alert changed; refresh")
            audit(db, user, "Drill alert " + status + " " + key)
        return dict(status=status, push=deliver(a, status))
