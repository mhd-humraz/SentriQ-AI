# SentriQ AI · Command

Local academic prototype for camera setup and footage review. **No hazard detection or emergency alerts are active.** Keep this development server on localhost.

## Start on Windows

Use Python 3.12 in PowerShell from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py operator
.\.venv\Scripts\python -m uvicorn app:app
```

Choose a password of at least 12 characters. Create the account once. On later starts run only the last command. Open [Command](http://127.0.0.1:8000/) and sign in as operator.

## First walkthrough

1. Add a station with an event, zone and camera label. SQLite persists these labels in command.sqlite. All users share this single workspace.
2. For authorized footage, use **Connect camera**, allow video access and select your webcam or DroidCam virtual camera if the desktop client exposes it. Disconnect releases the camera. The station directory does not automatically bind devices.
3. Use **Open video** for browser-compatible files. Playback stays in your browser. There is no server upload, recording or remote viewing yet.
4. Sign out. To add a read-only station viewer, run the account command with a different username and append `--role viewer`. Both roles can preview local media.

## Engineering notes

FastAPI serves the static JavaScript console and same-origin API. See [API docs](http://127.0.0.1:8000/docs). Session cookies expire after eight hours. Keep the database private. No public registration, rate limiting, tenant isolation or production TLS configuration is provided.

Run `python -m unittest` in the virtual environment. CI also checks JavaScript syntax and runs a Playwright walkthrough with a simulated camera and disposable account in a clean runner.

## Planned work

- Finish foundation with PostgreSQL/PostGIS migrations, organization permissions and React/TypeScript.
- Add authorized network streams, uploads, recording and processing workers.
- Evaluate crowd counting, motion and hazard models before risk fusion experiments.
- Build officer review, GIS and verified citizen test notifications. No automated public warnings.
