"""Consent-gated, explicitly enabled guest drill feed. No location retention."""

import json
import math
import os
import time
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from drill_delivery import route_for


class LocationCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    consent: Literal[True]
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    language: Literal["en", "ml", "hi"] = "en"


def distance_m(lat, lon, target_lat, target_lon):
    p, q = math.radians(lat), math.radians(target_lat)
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(
        math.radians(target_lon - lon) / 2
    ) ** 2
    return 12742000 * math.asin(math.sqrt(min(1, max(0, h))))


def attach(app, engine):
    @app.post("/api/citizen/drills")
    def drills(check: LocationCheck):
        org = os.getenv("CITIZEN_DRILL_ORG", "").strip()
        event = os.getenv("CITIZEN_DRILL_EVENT", "").strip()
        if not org or not event:
            raise HTTPException(503, "Citizen drill feed is disabled")
        now = time.time()
        with engine().connect() as db:
            rows = db.execute(
                text(
                    """SELECT id,event,zone,messages,lat,lon,radius,expires
                    FROM alerts WHERE org=:org AND event=:event
                    AND status='published' AND expires>:now
                    ORDER BY published DESC,id"""
                ),
                dict(org=org, event=event, now=now),
            ).mappings()
            results = []
            for row in rows:
                if distance_m(check.lat, check.lon, row["lat"], row["lon"]) <= row["radius"]:
                    results.append(
                        dict(
                            id=row["id"],
                            event=row["event"],
                            zone=row["zone"],
                            message=json.loads(row["messages"])[check.language],
                            expires=row["expires"],
                            drill=True,
                        )
                    )
                    route = route_for(row, check.language, now)
                    if route:
                        results[-1]["route"] = route
                    if len(results) == 50:
                        break
        return dict(drill_only=True, checked=now, alerts=results)
