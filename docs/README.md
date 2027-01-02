# SentriQ documentation

[Project home](../README.md) · [Setup and operator manual](SETUP.md) · [Code walkthrough](CODE.md)

[File-by-file guide and phone-free demo](FILES.md)

## Choose a starting point

| Goal | Guide |
|---|---|
| Understand the eight development phases | [Acceptance plan](PLAN.md) and [progress](PROGRESS.md) |
| Install the web console, configure cameras and select models | [Setup](SETUP.md) |
| Trace requests across the UI, API, models and storage | [Code guide](CODE.md) |
| Interpret count errors, runtime and sample limitations | [Validation](VALIDATION.md) |
| Configure consent, language, location and drill routes | [Citizen app](CITIZEN.md) |
| Pair the Android client and server, then test USB delivery | [Firebase](FIREBASE.md) |

Run backend and portal commands from the repository root. For Flutter commands, work inside `citizen_app/`. The guides live here independently of the code they describe.

## First demonstration without a phone

1. Follow the [Windows setup](../README.md). Sign in as an administrator. Create a Festival event zone and a Main Gate station. Station names label a source. Select the actual input separately.
2. Open an authorized local video. For live input, choose a webcam or the virtual webcam exposed by the DroidCam desktop client. Verify orientation and visibility.
3. Select the region. Enter square metres only when the ground area of that exact crop has been measured. Use **Analyze source** to send samples to the local backend.
4. Turn on aggregate retention for a reviewable session. Check **History & review**. Compare any candidate with the footage and record a decision. A session may legitimately have no incidents.
5. In **Command overview**, draft a zone drill with reviewed English, Malayalam and Hindi content. Select an expiry of 1–60 minutes. An administrator approves publication. Cancel the drill and inspect the audit record.
6. Disconnect the source. Remove demonstration footage according to the agreed retention policy. Keep exports private.

This exercise verifies the operator workflow. It does not verify phone receipt or campus safety.

## Common problems

| Symptom | Check |
|---|---|
| API docs open but the console returns 404 | Build the portal and restart Uvicorn. The static mount is selected at startup. |
| Camera missing | Start the desktop client, grant browser camera permission and check whether another app holds the device. |
| Missing hazard results | Check model availability with `python preflight.py`, selected modes and source quality. Missing data is unknown. |
| Empty guest results | Check consent, event and organization settings, zone boundaries, publication status and expiry. |
| USB phone cannot reach the API | Verify the authorized device and ADB reverse mapping for port 8000. A phone's loopback address ordinarily refers to the phone itself. |
