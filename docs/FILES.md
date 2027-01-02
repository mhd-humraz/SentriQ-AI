# SentriQ file guide

[Documentation](README.md) · [Request flow and API map](CODE.md) · [Setup](SETUP.md)

**ഫോൺ ഇല്ലാതെ ഡെമോ കാണിക്കാം.** ലാപ്‌ടോപ്പിൽ സെർവർ ഓടിച്ച് ബ്രൗസറിൽ ഒരു വീഡിയോ തുറക്കുക. ആദ്യം പ്ലേബാക്ക് കാണിക്കുക. തുടർന്ന് **Analyze source** അമർത്തി ഫലം കാണിക്കുക. റെക്കോർഡ് ചെയ്ത വീഡിയോയാണെന്ന് വ്യക്തമാക്കുക. ഫോണിലേക്കുള്ള അറിയിപ്പ് ഈ ഡെമോയുടെ ഭാഗമല്ല.

## What to open first

For a laptop demonstration, start with the [root README](../README.md). Use the repository root as the working directory. After initial installation, activate the Python environment and run `python -m uvicorn app:app`. Visit http://127.0.0.1:8000/ on the same laptop.

1. Sign in and create a station with event, zone and camera labels. A station describes a source but does not connect it.
2. Open a short, permitted browser-compatible clip or select the built-in webcam. Keep a local clip ready if webcam access is denied.
3. Choose a crop and start analysis. Leave ground area unset unless measured. Show the count and overlay, explaining how occlusion affects estimates.
4. To demonstrate history, enable aggregate retention before analysis and associate the station. Review the run. An incident is not guaranteed.
5. If showing the drill workflow, use a mapped zone and administrator approval. Cancel the test alert afterwards. Do not claim delivery to a phone.

Firebase, Flutter, ADB, the phone and a deployed server are unnecessary for this web demonstration. Install dependencies in advance. Test optional models and any online map tiles separately before promising an offline demo.

## Backend files at the repository root

| File | Responsibility and reason to keep it |
|---|---|
| app.py | Creates FastAPI, handles accounts, roles, stations and zones, attaches feature routes and serves the built console. Uvicorn imports this entry point. |
| media.py | Accepts uploads, streams authorized cameras, converts clips and receives frame samples. Keeps file handling separate from model calculations. |
| vision.py | Samples pedestrians from a saved clip. This bounded check lets staff preview a clip without running continuous analysis. |
| crowd.py | Processes individual frames, people, density, crossings and motion. Inspect this first when live estimates differ from expectations. |
| detectors.py | Provides model setup and detection helpers for optional visual features. Model availability and inference can be investigated separately from the UI. |
| fusion.py | Combines observed cues into an internal review result. This keeps the rule for raising a candidate inspectable. |
| intelligence.py | Computes the crowd index, forecasts and comparisons with a baseline. Time-series logic needs different tests from image detection. |
| history.py | Stores run observations and handles incident review and evaluation. It connects a result to its session for later inspection. |
| operations.py | Builds the command overview and controls draft, publication and cancellation. It separates human approval from model output. |
| citizen.py | Handles guest drill checks and geographic distance. Guest access is scoped separately from staff access. |
| drill_delivery.py | Checks reviewer-provided routes and sends optional Firebase refresh signals. Keeps provider failures separate from the guest query. |
| worker.py | Defines Celery jobs for database checks and scheduled cleanup. The worker runs independently of the local web server. |

## Database, dependencies and automation

| Path | Why it exists |
|---|---|
| requirements.txt | Core Python dependencies for the web API, data access and media pipeline. |
| requirements-ai.txt | Additional Torch dependency for optional model work. Keeps the default installation smaller. |
| requirements-push.txt | Firebase Admin dependency for sending refresh signals. The laptop-only path can skip it. |
| compose.yaml | Service definitions for the container-based infrastructure setup. |
| alembic.ini | Tells Alembic where to find the migration environment. |
| migrations/env.py | Connects the migration runner to the configured database. |
| migrations/versions/001_command.py | Establishes the initial command database schema. |
| migrations/versions/002_media.py | Adds shared media storage metadata. |
| migrations/versions/003_intelligence.py | Adds aggregate analysis and incident history. |
| migrations/versions/004_command.py | Adds station association and the test alert lifecycle. |
| .github/workflows/check.yml | Defines CI steps so repeatable checks can run outside a developer laptop. |
| .gitignore | Excludes local state, credentials, recordings, downloaded models and generated output from normal Git additions. |

## Web console under portal/

| File | Why it exists |
|---|---|
| index.html | Browser entry document and mount point for the React application. |
| main.tsx | Coordinates sign-in, workspace state, station management and the main screens. |
| preview.js | Controls browser video, camera access and recording. Check here for device and playback problems. |
| analysis.tsx | Collects analysis choices and presents sampled results. It links the source preview to the frame API. |
| library.tsx | Provides the shared clip interface so authorized recordings can be reused. |
| history.tsx | Displays stored runs and review actions separately from the current feed. |
| operations.tsx | Provides the command overview and test alert workflow for staff. |
| style.css | Shared layout and visual rules, including smaller screens. |
| package.json | Lists frontend dependencies and defines the test and build commands. |
| package-lock.json | Pins resolved npm versions for reproducible npm ci installations. |
| tsconfig.json | Sets TypeScript compiler and type-checking options. |

## Mobile and Firebase

Root scripts are optional for the web demo.

| File | Why it exists |
|---|---|
| campus_build.py | Retrieves or reuses Android configuration, validates pairing and runs Flutter checks and the debug build. |
| firebase_check.py | Checks project and app identifiers, backend URL and topic. The optional dry run validates sending without actual delivery. |
| usb_pilot.ps1 | Forwards port 8000 over USB and starts the loopback backend for one event. |
| firebase_usb.ps1 | Coordinates Firebase login, validation, APK creation and installation, then invokes the USB pilot. |
| citizen_app/lib/main.dart | Implements consent, language selection, location input, guest requests and result expiry in Flutter. |
| citizen_app/pubspec.yaml | Declares Flutter package metadata, dependencies and SDK constraints. |
| citizen_app/pubspec.lock | Records resolved package versions for repeatable Flutter builds. |
| citizen_app/restore_cache.py | Restores missing packages from a trusted lockfile when preparing the local cache. |
| citizen_app/test_engine.sh | Runs app tests with a prepared Flutter engine in a constrained environment. |
| citizen_app/test/widget_test.dart | Checks interactive guest UI behavior, including consent and expiry. |
| citizen_app/preview_test/offline_test.dart | Exercises the standalone preview separately from connected behavior. |

### Android files relative to citizen_app/android/

| File or related variants | Purpose |
|---|---|
| settings.gradle.kts | Registers build plugins and modules. |
| build.gradle.kts | Provides project-wide Android build configuration. |
| app/build.gradle.kts | Configures the Android application module, SDK settings and packaging. |
| gradle.properties | Sets Gradle build options. |
| gradle/wrapper/gradle-wrapper.properties | Selects the Gradle distribution used by the wrapper. |
| .gitignore | Keeps Android-specific local build output and machine settings out of source control. |
| app/src/main/AndroidManifest.xml | Declares application components and permissions for Android. |
| app/src/debug/AndroidManifest.xml | Adds debug-specific settings without changing the main manifest. |
| app/src/profile/AndroidManifest.xml | Supplies profile-build permissions for development tooling. |
| app/src/debug/res/xml/debug_network.xml | Allows local HTTP destinations for debug use while keeping other cleartext destinations disabled. |
| app/src/main/kotlin/com/sentriq/sentriq_citizen/MainActivity.kt | Hosts Flutter and handles native location permissions, location requests and push integration. |
| app/src/main/kotlin/com/sentriq/sentriq_citizen/DrillService.kt | Receives Firebase messages on Android. |
| app/src/main/res/drawable/launch_background.xml and drawable-v21/launch_background.xml | Define the launch background for different Android API levels. |
| app/src/main/res/values/styles.xml and values-night/styles.xml | Provide normal and night theme resources. |

## Tests and research tools

| File | Question it answers |
|---|---|
| test_app.py | Do staff API permissions, workspace and application workflows behave as expected? |
| test_citizen.py | Are drill access, expiry, routing and delivery behavior constrained correctly? |
| test_crowd.py | Do frame analysis calculations and edge cases behave as expected? |
| test_fusion.py | How do combined and missing cues affect review output? |
| test_intelligence.py | Do index, history and forecast calculations behave correctly? |
| test_firebase_check.py | Are invalid configurations rejected and sender checks performed without actual delivery? |
| browser_check.py | Can a browser sign in, create a station and zone, use a simulated camera, analyze frames, record and replay a clip? Use only with a disposable test account. |
| preflight.py | Which optional AI runtime components are available on this machine? |
| benchmark.py | Can small diagnostic dataset comparisons be reproduced? |
| benchmark_runtime.py | How fast does a seeded local video fixture run on this hardware? |
| evaluate.py | What are the count errors against labeled still images? |
| evaluate_fusion.py | How do incident rules compare against reviewed observations? |
| validate_release.py | Which cross-component release checks pass and which tools are missing? |

## Documents and generated files

The root README.md is the entry point. In docs/, README.md indexes guides, FILES.md explains file responsibilities, CODE.md traces requests, SETUP.md covers installation and operation, PLAN.md defines acceptance, PROGRESS.md records delivery status, VALIDATION.md explains measured results, CITIZEN.md covers the guest app and FIREBASE.md covers messaging and Android setup.

Generated folders such as portal/dist/, node_modules/, __pycache__/ and Flutter build output are separate from source. The local command.sqlite database and recordings/ can contain real work. Back them up before maintenance.

## Why these files stay separate

- Combining vision.py and crowd.py would couple clip sampling to frame analysis and require updating imports and tests. Combining fusion.py and intelligence.py would mix incident rules with forecasting.
- The USB launcher is usable independently. Folding it into the Firebase installer would complicate demonstrations without messaging.
- Migration revisions are referenced by existing databases. Keep the sequence intact. Android build variants and dependency lockfiles also have distinct tool-defined purposes.

For a simpler presentation, show only the five-file path from portal/analysis.tsx through media.py, crowd.py and fusion.py to history.py. This explains one sample without changing runtime dependencies.
