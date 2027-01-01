"""Bounded private footage ingestion and administrator-defined live feeds."""

import asyncio, json, os, secrets, subprocess, time
from pathlib import Path
from fastapi import Depends, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import text

LIMIT = 100 * 1024 * 1024
TTL = 86400
ROOT = Path(os.getenv("MEDIA_ROOT", "recordings"))
slots = asyncio.Semaphore(2)


def cameras(org):
    return {
        name: url
        for name, url in json.loads(os.getenv("CAMERAS_JSON", "{}"))
        .get(org, {})
        .items()
        if url.startswith(("rtsp://", "http://", "https://"))
    }


def path(key):
    return ROOT / (key + ".webm")


def purge(engine):
    with engine.begin() as db:
        for key in (
            db.execute(
                text("DELETE FROM clips WHERE created<=:cutoff RETURNING id"),
                dict(cutoff=time.time() - TTL),
            )
            .scalars()
            .all()
        ):
            path(key).unlink(missing_ok=True)


def convert(source, target):
    # Force supported containers and disable playlists and external inputs.
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                "mov,avi,matroska,webm",
                "-threads",
                "2",
                "-i",
                str(source),
                "-map",
                "0:v:0",
                "-an",
                "-t",
                "300",
                "-vf",
                "fps=20,scale=w='min(960,iw)':h=-2",
                "-c:v",
                "libvpx",
                "-deadline",
                "realtime",
                "-threads",
                "2",
                "-b:v",
                "1M",
                str(target),
            ],
            capture_output=True,
            timeout=120,
            check=True,
        )
        if target.stat().st_size < 512:
            raise HTTPException(422, "No usable video")
    except FileNotFoundError:
        raise HTTPException(503, "FFmpeg unavailable")
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        raise HTTPException(422, "Cannot decode this clip within processing limits")


def attach(app, engine, identity, operator, audit):
    @app.get("/api/media")
    def library(user=Depends(identity)):
        purge(engine())
        with engine().connect() as db:
            rows = db.execute(
                text(
                    "SELECT id,title,created FROM clips WHERE org=:org ORDER BY created DESC"
                ),
                user,
            ).mappings()
            return dict(clips=list(map(dict, rows)), sources=list(cameras(user["org"])))

    @app.post("/api/media", status_code=201)
    async def upload(request: Request, title: str, user=Depends(operator)):
        if not title.strip() or len(title) > 150:
            raise HTTPException(422, "Invalid title")
        if request.headers.get("content-type") != "application/octet-stream":
            raise HTTPException(415, "Send raw video")
        if slots.locked():
            raise HTTPException(429, "Processing busy. Try again shortly.")
        async with slots:
            ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
            key = secrets.token_hex(16)
            source = ROOT / (key + ".part")
            saved = False
            try:
                with source.open("xb") as output:
                    async for chunk in request.stream():
                        if output.tell() + len(chunk) > LIMIT:
                            raise HTTPException(413, "Maximum size is 100 MiB")
                        output.write(chunk)
                await asyncio.to_thread(convert, source, path(key))
                with engine().begin() as db:
                    db.execute(
                        text(
                            "INSERT INTO clips VALUES(:id,:org,:name,:title,:created)"
                        ),
                        dict(user, id=key, title=title.strip(), created=time.time()),
                    )
                    audit(db, user, "Uploaded clip " + key)
                saved = True
                return dict(id=key)
            finally:
                source.unlink(missing_ok=True)
                if not saved:
                    path(key).unlink(missing_ok=True)

    @app.get("/api/media/{key}")
    def play(key: str, user=Depends(identity)):
        with engine().connect() as db:
            found = db.execute(
                text(
                    "SELECT id FROM clips WHERE id=:key AND org=:org AND created>:cutoff"
                ),
                dict(user, key=key, cutoff=time.time() - TTL),
            ).scalar()
            if not found or not path(found).exists():
                raise HTTPException(404, "Unavailable clip")
            return FileResponse(path(found), media_type="video/webm")

    @app.delete("/api/media/{key}")
    def delete(key: str, user=Depends(operator)):
        with engine().begin() as db:
            if not db.execute(
                text("DELETE FROM clips WHERE id=:key AND org=:org"),
                dict(user, key=key),
            ).rowcount:
                raise HTTPException(404, "Unavailable clip")
            audit(db, user, "Removed clip " + key)
            path(key).unlink(missing_ok=True)

    @app.get("/api/live/{name}")
    async def live(name: str, request: Request, user=Depends(identity)):
        url = cameras(user["org"]).get(name)
        if not url:
            raise HTTPException(404, "Source not configured")

        async def frames():
            args = (
                ["-rtsp_transport", os.getenv("RTSP_TRANSPORT", "tcp")]
                if url.startswith("rtsp:")
                else []
            )
            proc = await asyncio.create_subprocess_exec(
                "ffmpeg",
                "-nostdin",
                "-protocol_whitelist",
                "rtsp,tcp,http,https,tls,rtp,udp,crypto",
                *args,
                "-i",
                url,
                "-an",
                "-vf",
                "fps=15,scale=854:-2",
                "-threads",
                "2",
                "-c:v",
                "libvpx",
                "-deadline",
                "realtime",
                "-g",
                "15",
                "-f",
                "webm",
                "-live",
                "1",
                "pipe:1",
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL
            )
            check = time.monotonic() + 15
            try:
                while True:
                    block = await asyncio.wait_for(proc.stdout.read(65536), 12)
                    if not block:
                        break
                    if time.monotonic() > check:
                        identity(request)
                        check = time.monotonic() + 15
                    yield block
            except (TimeoutError, HTTPException):
                pass
            finally:
                if proc.returncode is None:
                    proc.kill()
                await proc.wait()

        return StreamingResponse(frames(), media_type="video/webm")

    @app.post("/api/media/{key}/samples")
    def baseline(key: str, user=Depends(operator)):
        from vision import sample

        clip = play(key, user)
        try:
            return sample(clip.path)
        except ValueError as exc:
            raise HTTPException(422, str(exc))

    @app.post("/api/frames")
    async def analyze(
        request: Request,
        width: int,
        height: int,
        dt: float = 1,
        area: float | None = None,
        dense: bool = False,
        hazards: bool = False,
        profile: bool = False,
        run: str | None = None,
        restricted: bool = False,
        user=Depends(operator),
    ):
        import numpy as np
        from crowd import inspect_frame

        if (
            not 64 <= width <= 640
            or not 128 <= height <= 480
            or (area is not None and not 0.01 <= area <= 1e6)
        ):
            raise HTTPException(422, "Invalid dimensions or area")
        if request.headers.get("content-type") != "application/octet-stream":
            raise HTTPException(415, "Expected RGB bytes")
        size = width * height * 3
        buffer = bytearray()
        async for chunk in request.stream():
            if len(buffer) + len(chunk) > 2 * size:
                raise HTTPException(413, "Frame limit exceeded")
            buffer.extend(chunk)
        if len(buffer) not in (size, 2 * size):
            raise HTTPException(422, "Incomplete frame")
        frames = (
            np.frombuffer(buffer, dtype=np.uint8)
            .reshape(-1, height, width, 3)[:, :, :, ::-1]
            .copy()
        )
        if slots.locked():
            raise HTTPException(429, "Processor busy")
        try:
            async with slots:
                result = await asyncio.to_thread(
                    inspect_frame,
                    frames[-1],
                    frames[0] if len(frames) == 2 else None,
                    dt,
                    area,
                    dense,
                    hazards,
                    profile,
                )
                from intelligence import index

                result["index"] = index(result)
                if run:
                    from history import record

                    await asyncio.to_thread(
                        record, engine(), user, run, result, restricted
                    )
                return result
        except ValueError as exc:
            raise HTTPException(422, str(exc))
