# SentriQ AI · Command

Local research prototype for authorized campus video review. No AI detection or public warnings are active.

## Start on Windows

Use Python 3.12 and Node 22.12+ from the repository root. Stop the old server and back up command.sqlite before upgrading. The migration keeps existing accounts and stations under Default and expires old sessions.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci --prefix portal
npm run build --prefix portal
python -m alembic upgrade head
python app.py supervisor --role admin --org Default
python -m uvicorn app:app
```

Create the supervisor once with a unique username and password of 12+ characters. On restart activate the environment and run the last command. Visit [Command](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs).

## Workspace

Use the account command with a new organization to provision it. Usernames are unique across organizations. Admins manage roles within their organization. Changing roles invalidates the affected user's sessions. Operators and admins create, edit and delete stations. Each station groups event, zone and camera labels. Events and zones are derived from these labels, with no separate geometry or schedule editor. Viewers can browse and preview local footage.

Connect a webcam and select DroidCam if exposed by its desktop client. Open video plays a browser-compatible file locally. Disconnect releases the stream. Labels do not bind devices. Use only authorized sources.

In browsers with MediaRecorder, connect a camera and select **Record clip**. Confirm permission, then **Stop & save** before signing out. The console requests video only and ends recording automatically after about one minute. Downloads stay on the device. Store them privately and remove them after review.

## Infrastructure

SQLite works for local review. For a fresh PostGIS workspace set PG_PASSWORD to a random URL-safe password and run `docker compose up -d`. Once ready, set the following in both PowerShell windows before migration, account setup, API and worker startup.

```powershell
$env:DATABASE_URL="postgresql+psycopg://sentriq:$env:PG_PASSWORD@localhost:5433/sentriq"
$env:REDIS_URL="redis://localhost:6379/0"
```

Run `python -m celery -A worker:queue worker --pool=solo` in a separate terminal. Check via `python -c "from worker import preflight; print(preflight.delay().get(timeout=30))"`. The worker checks database revision and PostGIS availability. It does not process video yet.

SESSION_KEY defaults to a random per-process signing key. Restarting ends sessions unless a persistent random key of 32+ characters is supplied. Use one localhost API process. Keep secrets and the database private. Do not expose publicly. Production needs HTTPS with HTTPS=1, restricted HOSTS, rate limits and deployment review.

## Validation

Run `python -m unittest`, `npm test --prefix portal` and the build above. CI additionally runs Playwright with a simulated camera, Redis and PostGIS. For optional AI runtime preparation install requirements-ai.txt in a separate environment and run `python preflight.py` to inspect Torch, CUDA and FFmpeg. GPU compatibility requires testing on the intended machine.

See [requirements and validation plan](PLAN.md).
