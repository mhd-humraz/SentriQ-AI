# SentriQ AI

A local campus video review and drill management prototype. Staff can inspect camera footage, review crowd and hazard signals and approve multilingual test alerts. Guests can check active drills for their location.

**For controlled demonstrations only.** Counts and hazard candidates require human review. The core console works without Firebase or a phone.

## Start on Windows

Install Python 3.12, Node 22.12+ and FFmpeg with libvpx. From the repository root in PowerShell, run the following for a fresh installation. Back up an existing database before migration and skip account creation if already provisioned.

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

Open the [console](http://127.0.0.1:8000/) or [API reference](http://127.0.0.1:8000/docs). On later starts activate the environment and run the final command.

## Explore the project

- [Documentation and first demonstration](docs/README.md)
- [Architecture, code walkthrough and API routes](docs/CODE.md)
- [Setup, cameras and analysis](docs/SETUP.md)
- [Development progress and remaining checks](docs/PROGRESS.md)
