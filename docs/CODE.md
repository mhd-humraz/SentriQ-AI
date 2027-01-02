# How SentriQ works

[Documentation](README.md) · [Operator guide](SETUP.md)

## System boundaries

```mermaid
flowchart TD
  A[Camera or replay] --> B[React operator console]
  B --> C[FastAPI]
  C --> D[Frame analysis]
  D --> E[Signal review]
  E --> F[Optional run history]
  F --> G[Staff decision]
  G --> H[Administrator-approved drill]
  H --> I[Scoped guest API]
  H -. Optional refresh .-> J[Firebase]
  J -.-> K[Flutter app]
  K -->|Consent and coordinates| I
  I -->|Active matching drills| K
```

The decision path is illustrative. Staff can also draft a test alert without linking an incident. No detector publishes a warning automatically.

## 1. Startup, identity and storage

[app.py](../app.py) creates the FastAPI application. Read its login, logout and workspace handlers first. The module registers additional routes through each feature's `attach` function. Staff routes receive identity and permission helpers. The guest API has its own scope checks. The React build is mounted last so API paths take precedence.

The local database defaults to SQLite. [Alembic migrations](../migrations/) describe schema changes. An organization scopes staff data. A station groups event, zone and camera labels. Administrators manage roles and changes invalidate affected sessions. Operators can manage stations. Viewers can browse and preview local footage.

[compose.yaml](../compose.yaml) describes service infrastructure. [worker.py](../worker.py) contains Celery tasks. Keep the SQLite demonstration separate from PostgreSQL/PostGIS and Redis integration checks.

## 2. Follow one video sample

| Step | Code and responsibility |
|---|---|
| Render | [main.tsx](../portal/main.tsx) hosts the console. [preview.js](../portal/preview.js) handles the player. [library.tsx](../portal/library.tsx) manages shared clips. |
| Select | [analysis.tsx](../portal/analysis.tsx) provides analysis controls. Local playback alone does not request inference. |
| Receive | [media.py](../media.py) handles media storage, conversion, live sources and frame requests. Compare POST /api/frames with POST /api/media/{key}/samples. |
| Sample a clip | [vision.py](../vision.py) samples pedestrians. This short diagnostic is distinct from continuous frame analysis. |
| Analyze | [crowd.py](../crowd.py) implements inspect_frame, people, density, crossings and motion. [detectors.py](../detectors.py) supports optional detectors. Check model licensing before downloading weights. |
| Interpret | [fusion.py](../fusion.py) uses assess to combine observations. [intelligence.py](../intelligence.py) implements the index, forecast and evaluation. Forecasts require eligible live history. |
| Retain | [history.py](../history.py) handles runs, aggregate records and incident decisions. [history.tsx](../portal/history.tsx) displays review information. |

Example: if a count looks wrong, compare the original frame and crop first. Check model availability and whether dense mode was enabled. Verify the measured area separately. Changing the area changes the density interpretation without correcting a missed person.

## 3. Follow one drill

1. [operations.tsx](../portal/operations.tsx) presents station context and test alert controls. [operations.py](../operations.py) handles the draft, approval and cancellation lifecycle.
2. [drill_delivery.py](../drill_delivery.py) checks event scope and optional credentials. A configured sender can send a short-lived refresh signal. Provider acceptance alone cannot establish delivery.
3. [main.dart](../citizen_app/lib/main.dart) handles guest language, consent, location and display. [citizen.py](../citizen.py) checks eligible drills and geographic distance. A reviewed route is optional. It cannot dynamically establish which path is safe.
4. Test cancellation with a fresh guest check. Also test expired results, consent withdrawal and a location outside the zone.

## 4. API map

The running server's [OpenAPI interface](http://127.0.0.1:8000/docs) contains request schemas. Use a disposable test database when exercising mutations.

| Area | Representative endpoints |
|---|---|
| Identity | POST /api/login, POST /api/logout, GET /api/workspace |
| Stations and zones | POST /api/stations, PUT /api/stations/{station_id}, PUT /api/zones |
| Video | GET or POST /api/media, GET /api/live/{name}, POST /api/frames |
| Review | POST /api/runs, GET /api/runs/{key}, GET /api/runs/{key}/evaluation, PATCH /api/incidents/{key} |
| Drills | GET /api/operations, POST /api/alerts, PATCH /api/alerts/{key}, POST /api/citizen/drills |

## 5. Changing the project

- UI changes belong in [portal](../portal/). Edit the source and rebuild. Generated dist files are ignored.
- For a new observation, follow the frame path above. Add tests for missing inputs and false positives before displaying it. Use a migration if persisted data changes.
- For a guest contract change, update the server, Dart client and both test suites together. Check all languages and expired data.
- [campus_build.py](../campus_build.py) prepares the Android configuration and debug build. [firebase_check.py](../firebase_check.py) checks project pairing and optionally validates sending without delivery. [firebase_usb.ps1](../firebase_usb.ps1) coordinates the Windows workflow with [usb_pilot.ps1](../usb_pilot.ps1).
- Keep private keys, camera credentials, recordings, databases and generated artifacts outside version control. Never put a server service account key in the mobile app.
