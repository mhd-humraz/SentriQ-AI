"""SentriQ Command — same-origin API and console."""

import argparse, getpass, hashlib, logging, os, secrets, time
from pathlib import Path
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///command.sqlite"))
key = os.getenv("SESSION_KEY") or secrets.token_urlsafe(48)
if len(key) < 32:
    raise RuntimeError("SESSION_KEY needs at least 32 characters")
app = FastAPI(title="SentriQ Command", version="0.2")
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=os.getenv("HOSTS", "localhost,127.0.0.1,testserver").split(","),
)
log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def protections(request: Request, call_next):
    if request.method in ("POST", "PATCH", "DELETE", "PUT") and request.headers.get(
        "sec-fetch-site"
    ) in ("cross-site", "same-site"):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Permissions-Policy": "camera=(self), microphone=()",
        }
    )
    return response


def digest(password, salt):
    return hashlib.scrypt(
        password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=67108864
    )


def audit(db, user, action):
    db.execute(
        text(
            "INSERT INTO audit(org,actor,action,created) VALUES(:org,:name,:action,:created)"
        ),
        dict(user, action=action, created=time.time()),
    )


def create_user(name, password, role, org="Default"):
    if (
        not name.strip()
        or not org.strip()
        or len(password) < 12
        or role not in ("viewer", "operator", "admin")
    ):
        raise ValueError(
            "Provide names, valid role and at least 12 password characters"
        )
    salt = secrets.token_bytes(16)
    with engine.begin() as db:
        db.execute(
            text("INSERT INTO organizations VALUES (:org) ON CONFLICT DO NOTHING"),
            {"org": org.strip()},
        )
        db.execute(
            text("INSERT INTO users VALUES (:name,:org,:salt,:digest,:role)"),
            dict(
                name=name.strip(),
                org=org.strip(),
                salt=salt,
                digest=digest(password, salt),
                role=role,
            ),
        )


def token(request):
    return hashlib.sha256(request.cookies.get("session", "").encode()).hexdigest()


def identity(request: Request):
    try:
        claims = jwt.decode(
            request.cookies.get("session", ""),
            key,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in to continue")
    with engine.connect() as db:
        user = (
            db.execute(
                text("""SELECT users.name,role,org FROM sessions JOIN users USING(name)
   WHERE token=:token AND expiry>:now AND users.name=:name"""),
                dict(token=token(request), now=time.time(), name=claims["sub"]),
            )
            .mappings()
            .first()
        )
    if not user:
        raise HTTPException(401, "Session expired")
    return dict(user)


class Login(BaseModel):
    name: str
    password: str


@app.post("/api/login")
def login(data: Login, response: Response):
    with engine.begin() as db:
        user = (
            db.execute(
                text("SELECT * FROM users WHERE name=:name"),
                {"name": data.name.strip()},
            )
            .mappings()
            .first()
        )
        result = digest(data.password, user["salt"] if user else bytes(16))
        if not user or not secrets.compare_digest(result, user["digest"]):
            log.warning("Sign-in rejected")
            raise HTTPException(401, "Check your username and password")
        expiry = int(time.time()) + 28800
        signed = jwt.encode(
            dict(sub=user["name"], exp=expiry, jti=secrets.token_hex(16)),
            key,
            algorithm="HS256",
        )
        db.execute(
            text("DELETE FROM sessions WHERE expiry<=:now"), dict(now=time.time())
        )
        db.execute(
            text("INSERT INTO sessions VALUES(:token,:name,:expiry)"),
            dict(
                token=hashlib.sha256(signed.encode()).hexdigest(),
                name=user["name"],
                expiry=expiry,
            ),
        )
        audit(db, user, "Sign in")
        response.set_cookie(
            "session",
            signed,
            max_age=28800,
            httponly=True,
            samesite="strict",
            secure=os.getenv("HTTPS") == "1",
        )
        return {"name": user["name"], "role": user["role"]}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with engine.begin() as db:
        db.execute(
            text("DELETE FROM sessions WHERE token=:token"), dict(token=token(request))
        )
    response.delete_cookie("session")


@app.get("/api/workspace")
def workspace(user=Depends(identity)):
    with engine.connect() as db:
        zones = (
            db.execute(
                text(
                    "SELECT id,event,zone,lat,lon,radius FROM zones WHERE org=:org ORDER BY event,zone"
                ),
                user,
            )
            .mappings()
            .all()
        )
        stations = (
            db.execute(
                text("SELECT * FROM stations WHERE org=:org ORDER BY id DESC"), user
            )
            .mappings()
            .all()
        )
        members = (
            db.execute(
                text("SELECT name,role FROM users WHERE org=:org ORDER BY name"), user
            )
            .mappings()
            .all()
            if user["role"] == "admin"
            else []
        )
        return dict(
            user=user,
            stations=list(map(dict, stations)),
            zones=list(map(dict, zones)),
            members=list(map(dict, members)),
        )


@app.patch("/api/members/{name}/{role}")
def change_role(name: str, role: str, user=Depends(identity)):
    if (
        user["role"] != "admin"
        or name == user["name"]
        or role not in ("operator", "viewer", "admin")
    ):
        raise HTTPException(403, "Role change denied")
    with engine.begin() as db:
        changed = db.execute(
            text("UPDATE users SET role=:role WHERE name=:target AND org=:org"),
            dict(user, target=name, role=role),
        )
        if not changed.rowcount:
            raise HTTPException(404, "Member missing")
        db.execute(text("DELETE FROM sessions WHERE name=:target"), dict(target=name))
        audit(db, user, f"Assigned {name} to {role}")


class Station(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event: str = Field(min_length=1, max_length=80)
    zone: str = Field(min_length=1, max_length=80)
    camera: str = Field(min_length=1, max_length=80)


def operator(user=Depends(identity)):
    if user["role"] == "viewer":
        raise HTTPException(403, "Operator access required")
    return user


@app.post("/api/stations", status_code=201)
def add(data: Station, user=Depends(operator)):
    return save(data, None, user)


@app.put("/api/stations/{station_id}")
def save(data: Station, station_id: int, user=Depends(operator)):
    try:
        with engine.begin() as db:
            query = (
                "INSERT INTO stations(org,event,zone,camera,author) VALUES(:org,:event,:zone,:camera,:name)"
                if station_id is None
                else "UPDATE stations SET event=:event,zone=:zone,camera=:camera WHERE org=:org AND id=:id"
            )
            result = db.execute(
                text(query + " RETURNING id"),
                dict(user, id=station_id, **data.model_dump()),
            ).scalar()
            if result is None:
                raise HTTPException(404, "Station missing")
            db.execute(
                text(
                    "INSERT INTO zones(org,event,zone) VALUES(:org,:event,:zone) ON CONFLICT DO NOTHING"
                ),
                dict(user, **data.model_dump()),
            )
            db.execute(
                text("UPDATE runs SET station_id=NULL WHERE org=:org AND station_id=:id"),
                dict(user, id=station_id),
            )
            audit(db, user, f"Saved station {result}")
            return dict(id=result)
    except IntegrityError:
        raise HTTPException(409, "Station already registered")


@app.delete("/api/stations/{station_id}")
def remove(station_id: int, user=Depends(operator)):
    with engine.begin() as db:
        if not db.execute(
            text("DELETE FROM stations WHERE org=:org AND id=:id"),
            dict(user, id=station_id),
        ).rowcount:
            raise HTTPException(404, "Station missing")
        db.execute(
            text("UPDATE runs SET station_id=NULL WHERE org=:org AND station_id=:id"),
            dict(user, id=station_id),
        )
        audit(db, user, f"Removed station {station_id}")


class Area(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event: str = Field(min_length=1, max_length=80)
    zone: str = Field(min_length=1, max_length=80)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    radius: float = Field(gt=0, le=50000)


@app.put("/api/zones")
def put_zone(data: Area, user=Depends(operator)):
    with engine.begin() as db:
        db.execute(
            text(
                """INSERT INTO zones(org,event,zone,lat,lon,radius)
  VALUES(:org,:event,:zone,:lat,:lon,:radius)
  ON CONFLICT(org,event,zone) DO UPDATE SET lat=excluded.lat, lon=excluded.lon, radius=excluded.radius"""
            ),
            dict(user, **data.model_dump()),
        )
        audit(db, user, "Set zone boundary")


@app.delete("/api/zones/{zone_id}")
def drop_zone(zone_id: int, user=Depends(operator)):
    with engine.begin() as db:
        if not db.execute(
            text(
                """DELETE FROM zones WHERE org=:org AND id=:id AND NOT EXISTS
   (SELECT 1 FROM stations s WHERE s.org=zones.org AND s.event=zones.event AND s.zone=zones.zone)"""
            ),
            dict(user, id=zone_id),
        ).rowcount:
            raise HTTPException(
                409, "Remove assigned stations first or refresh the directory"
            )
        audit(db, user, "Removed zone")


from media import attach

attach(app, lambda: engine, identity, operator, audit)
from history import attach as attach_history

attach_history(app, lambda: engine, identity, operator, audit)
from operations import attach as attach_operations

attach_operations(app, lambda: engine, identity, operator, audit)
from citizen import attach as attach_citizen

attach_citizen(app, lambda: engine)

if Path("portal/dist/index.html").exists():
    app.mount("/", StaticFiles(directory="portal/dist", html=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("--org", default="Default")
    parser.add_argument(
        "--role", choices=["admin", "operator", "viewer"], default="operator"
    )
    args = parser.parse_args()
    create_user(
        args.username,
        getpass.getpass("New password (12+ characters): "),
        args.role,
        args.org,
    )
