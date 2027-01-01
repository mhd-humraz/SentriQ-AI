"""Local SentriQ operator console."""
import argparse
import getpass
import hashlib
import secrets
import sqlite3
import time
from contextlib import closing

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()
DB = "command.sqlite"


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt BLOB, digest BLOB, role TEXT);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT, expiry REAL);
    CREATE TABLE IF NOT EXISTS stations(id INTEGER PRIMARY KEY, event TEXT, zone TEXT,
        camera TEXT, author TEXT, UNIQUE(event, zone, camera));
    """)
    return db


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=67108864)


def create_user(name, password, role):
    if not name.strip() or len(password) < 12:
        raise ValueError("Enter a username and at least 12 password characters")
    salt = secrets.token_bytes(16)
    with closing(connect()) as db, db:
        db.execute("INSERT INTO users VALUES (?,?,?,?)",
                   (name.strip(), salt, digest(password, salt), role))


def token(request):
    return hashlib.sha256(request.cookies.get("session", "").encode()).hexdigest()


def identity(request: Request):
    with closing(connect()) as db:
        user = db.execute("""SELECT users.name, role FROM sessions JOIN users USING(name)
            WHERE token=? AND expiry>?""", (token(request), time.time())).fetchone()
    if not user:
        raise HTTPException(401, "Sign in to continue")
    return dict(user)


class Login(BaseModel):
    name: str
    password: str


@app.post("/api/login")
def login(data: Login, response: Response):
    with closing(connect()) as db, db:
        user = db.execute("SELECT * FROM users WHERE name=?", (data.name.strip(),)).fetchone()
        check = digest(data.password, user["salt"] if user else bytes(16))
        if not user or not secrets.compare_digest(check, user["digest"]):
            raise HTTPException(401, "Check your username and password")
        key = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expiry<=?", (time.time(),))
        db.execute("INSERT INTO sessions VALUES(?,?,?)",
                   (hashlib.sha256(key.encode()).hexdigest(), user["name"], time.time()+28800))
        response.set_cookie("session", key, max_age=28800, httponly=True, samesite="strict")
    return {"name": user["name"], "role": user["role"]}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM sessions WHERE token=?", (token(request),))
    response.delete_cookie("session")


@app.get("/api/workspace")
def workspace(user=Depends(identity)):
    with closing(connect()) as db:
        return dict(user=user, stations=[dict(r) for r in db.execute(
            "SELECT * FROM stations ORDER BY id DESC")])


class Station(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event: str = Field(min_length=1, max_length=80)
    zone: str = Field(min_length=1, max_length=80)
    camera: str = Field(min_length=1, max_length=80)


@app.post("/api/stations", status_code=201)
def add(data: Station, user=Depends(identity)):
    if user["role"] != "operator":
        raise HTTPException(403, "Operator access required")
    with closing(connect()) as db, db:
        try:
            result = db.execute("INSERT INTO stations(event,zone,camera,author) VALUES(?,?,?,?)",
                                (data.event, data.zone, data.camera, user["name"]))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Station already registered")
        return {"id": result.lastrowid}


app.mount("/", StaticFiles(directory="web", html=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("--role", choices=["operator", "viewer"], default="operator")
    args = parser.parse_args()
    create_user(args.username, getpass.getpass("New password (12+ characters): "), args.role)
