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

Upload an authorized video and choose **Sample pedestrians**. This uses the installed pose detector or OpenCV HOG fallback on one frame per second for up to 12 seconds, returning the number of candidate boxes per sampled frame. It runs on CPU without downloading weights. No face templates, identities or tracking data are generated. Samples are displayed in the current browser session only.

This detector is a sparse-scene baseline. Occlusion, camera angle, low resolution and dense scenes can cause large errors. A zero does not establish that a scene is empty. The tests use synthetic video to verify the pipeline. Accuracy, live crowd counting, density maps and risk prediction remain unevaluated.

For HTTP sources use a streamable format. For MP4 on servers without byte-range support, place the index first (fast start). A regular MP4 with a trailing index failed the non-seekable HTTP fixture. Use Open video or Upload for ordinary files.

### Live analysis and calibration

After connecting an authorized camera or playing a clip, an operator can choose **Analyze source**. This explicitly sends reduced RGB samples to the same API. Local playback alone sends no frames. There is no frame archive for this endpoint. Stop analysis or disconnect to end sampling.

For fixed cameras set crop percentages and optionally enter the surveyed ground area of that exact rectangle in square metres. This is manual area calibration only. It does not reconstruct perspective, depth or ground speed. The area must be rechecked when the view changes. The relative heatmap is normalized separately for every frame. Farneback optical flow gives 90th percentile image speed and dominant direction. Matching detection centers across the vertical line approximates crossings, without tracking identities. Box count change is detections per second. Motion metrics are withheld across gaps over three seconds. Rapid flow, conflicting directions and clustered low-motion detections are heuristic review flags. They have no validated safety thresholds.

Optional model: [CSRNet Lite by Muhammad Asif Khan](https://huggingface.co/muasifk/CSRNet_lite), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Run `python detectors.py` and `python crowd.py` to fetch the pinned ONNX artifact with SHA-256 verification, then enable CSRNet Lite in Region & calibration. No weights are bundled. The adapter assumes ImageNet RGB normalization, stretches to 1024×768 and sums nonnegative map values. Preprocessing and count scale are unverified. The original adapter produced 21.6 on an empty synthetic pattern. Dense mode now falls back to pose detections below three person boxes. Do not rely on this model for occupancy or alerts.

For labeled still images held out by scene, prepare a CSV headed image,count,scene with paths relative to the CSV. Run `python evaluate.py heldout.csv` and repeat with `--dense`. Compare accepted counts, rejections, MAE and RMSE. These are evaluation tools. No benchmark dataset or campus accuracy result is included.

## Phase 4 pilot

Enable restricted-region review under Region & calibration. The selected rectangle is the monitored area. Two comparable frames with detection centers within 60 analysis pixels produce an internal review indication. This does not prove an entry, track identity or notify anyone. Reconfigure the region when changing sources. See below for experimental hazard review.

### Optional detection models and evidence

Before starting the server, review the model terms linked below. Use these commands from your activated Python environment. The commands fetch version-pinned weights and verify their SHA-256 digests. No model weights, datasets or camera images are included in Git.

```powershell
python detectors.py
python crowd.py
```

- [Xenova YOLOv8n pose](https://huggingface.co/Xenova/yolov8n-pose) and [tanzfisch fire/smoke ONNX export](https://huggingface.co/tanzfisch/fire-smoke-yolov8n-onnx) are labeled AGPL-3.0 by their publishers. The latter is an export of rabahdev/fire-smoke-yolov8n. MODEL_DIR defaults to models. CSR_MODEL independently defaults to models/CSRNet_lite.onnx.
- Pose weights enable person boxes in place of HOG. Dense mode is optional. Its Shanghai B calibration is an additional opt-in intended only for reproducing the pilot. It can introduce large errors outside the sample. See [validation notes](VALIDATION.md).
- Select **Fire, smoke & fall review** before **Analyze source**. The server processes the selected crop. Fire and smoke use a 0.50 score threshold. Two boxes of the same type overlapping above 0.15 IoU register as repeated. Confidence scores are detector scores, not probabilities of an incident.
- Possible falls require a change from upright to horizontal torso geometry with overlapping boxes and downward center movement. This is a heuristic. Sitting, camera motion and occlusion may mislead it. A fall between sampled frames may be missed.
- The browser keeps up to five recent review frames in memory, replacing closely spaced candidates. Downloading a snapshot creates a local JPEG containing the heatmap and candidate annotations. Source changes clear the in-memory list. Downloads must be handled privately. No emergency dispatch or public notification is connected.

## Phase 5 signal correlation

The internal signal review lists distinct hazard and movement cues, missing inputs and a versioned rule. A repeated fire or smoke candidate, or a possible fall transition, together with a motion flag in the same frame pair triggers combined review. This is an experimental triage rule. It cannot establish causation or predict a disaster. Experimental numeric crowd scoring and time-series forecasting are described below. Public messaging remains disabled.

### Aggregate session history and experimental forecasting

Optional **Retain aggregate metrics** starts a new private analysis session. The current source state labels it live or replay. No images are stored by this feature. Review snapshots remain browser-local. The history stores model name, count, weighted indicators and hazard cues at most once per second, with a 24-hour session lifetime. Opening history or running the existing scheduled cleanup deletes expired sessions and incident records. Audit actions retain only metadata. Use a new session when changing source or calibration.

The experimental crowd index uses the blueprint weights of 35 for density, 25 for motion, 20 for bottleneck, 10 for growth and 10 for conflict. The implementation divides density by 5 people/m², the image-motion percentile by 45 pixels/s and positive box growth by 3/s, clamping each normalized value to one. Bottleneck and conflict indicators are binary. These are unvalidated engineering assumptions, not operational crowd limits. Missing measured ground area or comparable frames suppresses the entire numeric index. Hazard co-occurrence remains a separate explainable review rule; detector scores are not probabilities.

Open **History & review**, select a session and inspect recent samples. Only live sessions have forecasts. A contiguous same-model sequence with 12 or more complete samples spanning at least 60 seconds and no gaps longer than eight seconds is required. Predictions are clipped linear extrapolations over 1/3/5 minutes and compared with persistence. Stale sequences suppress forecasts. Fit residual RMSE is descriptive, not a confidence interval. Use only constant camera geometry and operator-supplied correct calibration. No automatic warnings or routing.

A repeated fire/smoke cue, fall transition, combined signal or opted-in restricted-region cue creates one internal incident per type per analysis session. The reviewer confirms or dismisses with a required note. Repeated observations update pending records without duplicates. Reviews are audited and terminal for that session; start a new session for another occurrence. Confirming an observation does not publish an alert.

Migration 003 adds aggregate history and incident tables. Back up the database before applying `python -m alembic upgrade head`.

### Phase 5 evaluation

Run `python evaluate_fusion.py labeled.jsonl` with independently reviewed JSONL rows containing `observation` (API response without the heat image) and boolean `positive` for the defined incident class. The CLI compares threshold-based, independent hazard and correlated detection rules, with unknown observations counted separately. Threshold 50 is a research parameter. Precision/recall are conditional on available observations. Run `python evaluate_fusion.py series.jsonl --forecast` with rows containing created (seconds), score and model from one steady, verified live session to compare rolling-origin forecast MAE.

The synthetic trend test with 80 points at 5-second intervals and a rise of 0.5 per sample yielded linear MAE 0 and persistence MAE 6, 18, 30 at 1/3/5 minutes (56, 32, 8 scored origins). This tests code on a deliberately linear sequence. It is not predictive performance on a real crowd. Independent labeled hazard sequences and forecast validation remain outstanding.

## Phase 6 command operations

Open **Command overview** to inspect your organization's mapped zones, the most recent station session, pending incident count, test alerts and audit records. Associate the analysis session with a registered station before starting retained metrics. Editing or deleting a station detaches its retained sessions. Start a new session after editing. A recent live observation is at most eight seconds old. Replay, stale and unobserved stations do not show a live count or index. The dashboard does not sum overlapping camera counts. Geographic circles describe configured zones, not actual crowd footprints. The optional OpenStreetMap background requests external tiles.

Create a test alert for a mapped zone, optionally link a confirmed observation from that station's zone, enter all three reviewed translations and select an expiry of 1–60 minutes. An administrator must approve publication. Cancellation revokes the test alert; expired alerts do not remain active. This is a drill workflow only. Optional Firebase refresh signals require separate configuration. No emergency messages or SMS are sent. Export JSON from Reports & audit; keep it private. Only administrators see the audit trail.

In History & review, use live-session evaluation to inspect rolling-origin forecast error against persistence. Evaluation requires a verified stationary camera and enough complete observations. Do not equate engineering checks with real-world safety performance.

Migration 004 adds station association and the alert lifecycle. Back up the database, stop the old server, apply `python -m alembic upgrade head`, and rebuild the portal.

## Phase 7 starter

See [SentriQ Citizen](CITIZEN.md). The Flutter prototype checks a consent-gated, language-specific drill feed. The server endpoint is disabled by default and can be enabled only for a configured organization and event. It filters published, unexpired alerts by their approved geographic snapshot. No citizen coordinates are stored. No live emergency warnings are available.

### Phase 7 drill updates and Phase 8 validation

See [Android configuration](CITIZEN.md) for optional Firebase event updates and reviewer-provided drill routes. Both are disabled without configuration. See [validation](VALIDATION.md) for runtime measurements and remaining device and field checks.

See the [Firebase and Android setup guide](FIREBASE.md) for campus builds and device acceptance.
