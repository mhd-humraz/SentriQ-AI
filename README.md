# SentriQ AI · Command

Local research prototype for authorized campus video review. Experimental pedestrian sampling is available on shared clips. No public warnings are active.

## Start on Windows

Use Python 3.12, FFmpeg with libvpx on PATH and Node 22.12+ from the repository root. Stop the old server and back up command.sqlite before upgrading. The migration keeps existing accounts and stations under Default and expires old sessions.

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

Use the account command with a new organization to provision it. Usernames are unique across organizations. Admins manage roles within their organization. Changing roles invalidates the affected user's sessions. Operators and admins create, edit and delete stations. Each station groups event, zone and camera labels. Use Event zones to create an event with its first circular zone or edit existing geographic boundaries. Unassigned zones can be removed. Viewers can browse and preview local footage.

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

## Network sources and shared clips

In PowerShell configure only trusted administrator-controlled feeds before starting the API. Use short camera names without slashes. The following is an example address. Replace it with your authorized source. The organization name must match exactly.

```powershell
$env:CAMERAS_JSON='{"Default":{"Gate":"rtsp://192.0.2.10/stream"}}'
```

RTSP defaults to TCP. Set RTSP_TRANSPORT to udp for UDP cameras. Direct HTTP(S) video streams are also supported. Keep credentials outside Git and restrict network access to approved cameras. FFmpeg runs under the server account. Browser controls support playback and pause. Disconnect closes the source. A camera loss triggers up to three retries, where possible using the original device ID. Recording stops on a disconnect. Network recording depends on browser captureStream support. FPS and decode timing describe rendered frames, not end-to-end delay or AI performance.

Operators can share authorized clips with their organization. The API accepts raw bytes up to 100 MiB, converts at most the first five minutes to silent WebM, and removes temporary originals. The two-minute conversion timeout may reject large or complex files. Keep MEDIA_ROOT (default recordings) private, outside any web root, on storage shared by API and worker. Access expires after 24 hours. Cleanup runs when the library opens and every 15 minutes if running a Celery worker plus `python -m celery -A worker:queue beat`. Stop playback before deleting a file on Windows. Downloaded copies must be managed separately.

This is a trusted local pilot. Use an isolated media processor and storage quotas before accepting untrusted uploads. Do not use it for operational safety decisions.

## Phase 3 experiment

Upload an authorized video and choose **Sample pedestrians**. This runs the OpenCV 4 HOG linear SVM on one frame per second for up to 12 seconds, returning the number of candidate boxes per sampled frame. It runs on CPU without downloading weights. No face templates, identities or tracking data are generated. Samples are displayed in the current browser session only.

This detector is a sparse-scene baseline. Occlusion, camera angle, low resolution and dense scenes can cause large errors. A zero does not establish that a scene is empty. The tests use synthetic video to verify the pipeline. Accuracy, live crowd counting, density maps and risk prediction remain unevaluated.

For HTTP sources use a streamable format. For MP4 on servers without byte-range support, place the index first (fast start). A regular MP4 with a trailing index failed the non-seekable HTTP fixture. Use Open video or Upload for ordinary files.

### Live analysis and calibration

After connecting an authorized camera or playing a clip, an operator can choose **Analyze source**. This explicitly sends reduced RGB samples to the same API. Local playback alone sends no frames. There is no frame archive for this endpoint. Stop analysis or disconnect to end sampling.

For fixed cameras set crop percentages and optionally enter the surveyed ground area of that exact rectangle in square metres. This is manual area calibration only. It does not reconstruct perspective, depth or ground speed. The area must be rechecked when the view changes. The relative heatmap is normalized separately for every frame. Farneback optical flow gives 90th percentile image speed and dominant direction. Matching HOG centers across the vertical line approximates crossings, without tracking identities. HOG change is detections per second. Motion metrics are withheld across gaps over three seconds. Rapid flow, conflicting directions and clustered low-motion detections are heuristic review flags. They have no validated safety thresholds.

Optional model: [CSRNet Lite by Muhammad Asif Khan](https://huggingface.co/muasifk/CSRNet_lite), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Run `python crowd.py` to fetch the pinned ONNX artifact with SHA-256 verification, then enable CSRNet Lite in Region & calibration. No weights are bundled. The adapter assumes ImageNet RGB normalization, stretches to 1024×768 and sums nonnegative map values. Preprocessing and count scale are unverified. A synthetic FFmpeg test pattern with no people returned 21.6. Do not rely on this model for occupancy or alerts.

For labeled still images held out by scene, prepare a CSV headed image,count,scene with paths relative to the CSV. Run `python evaluate.py heldout.csv` and repeat with `--dense`. Compare accepted counts, rejections, MAE and RMSE. These are evaluation tools. No benchmark dataset or campus accuracy result is included.

## Phase 4 pilot

Enable restricted-region review under Region & calibration. The selected rectangle is the monitored area. Two comparable frames with HOG centers within 60 analysis pixels produce an internal review indication. This does not prove an entry, track identity or notify anyone. Reconfigure the region when changing sources. Fire, smoke and fall detection remain future work.
