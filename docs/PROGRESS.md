# Delivery status and verification

[Documentation](README.md) · [Acceptance criteria](PLAN.md) · [Measurements](VALIDATION.md)

Baseline reviewed on 2 January 2027 at [d4056f1](https://github.com/mhd-humraz/SentriQ-AI/commit/d4056f1147e06e828b14cf0e98f42719817517e4). This is a development snapshot. The latest local run recorded 42 passing Python tests, portal type checking and build, simulated browser capture, clip download and playback, shared library and logout. These checks do not certify real-world reliability.

| Phase | Implemented | Next evidence needed |
|---|---|---|
| 1 Foundation | Organization accounts, roles, migrations, React portal | Repeat infrastructure checks on the intended deployment |
| 2 Video | Camera preview, recording, replay, uploads and network sources | Campus camera recovery and retention checks |
| 3 Crowd | Person sampling, optional dense model and crop calibration | Independent counts by scene and camera angle |
| 4 Hazards | Restricted region, smoke, fire and fall candidates | Positive and negative footage for each condition |
| 5 Fusion | Signal correlation and experimental trend evaluation | False alarms per hour, lead time and baseline comparisons |
| 6 Operations | Review, approval, revocation and audit records | Rehearsal with separate operators and administrators |
| 7 Citizen | Three languages, consent, zone checks and optional route display | Firebase configuration and physical phone tests |
| 8 Validation | Automated checks, diagnostic measurements and guides | Campus hardware results, privacy review and failure logs |

## Android status

Earlier Flutter checks passed. The last full environment lacked the Flutter SDK. Preview and USB packages were built separately. Firebase registration was recorded, but CLI authorization was lost after a workspace restart. The Android configuration download, real sender validation and connected APK delivery are pending. Mocked sender tests do not establish device receipt.

## Repeatable checks

Run these from the repository root after installing dependencies.

~~~powershell
python -m unittest
npm test --prefix portal
npm run build --prefix portal
python -m alembic upgrade head
~~~

For the browser test use a disposable database and the test account setup from the [CI workflow](../.github/workflows/check.yml). Never create that test account on a shared installation. Run [browser_check.py](../browser_check.py) against the test server on port 8000.

~~~powershell
cd citizen_app
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub
cd ..
~~~

[validate_release.py](../validate_release.py) checks multiple components and reports missing tools as failures. Use [benchmark_runtime.py](../benchmark_runtime.py) for synthetic throughput, [evaluate.py](../evaluate.py) for labeled counts and [evaluate_fusion.py](../evaluate_fusion.py) for signal comparisons. Record the revision, hardware, model versions and sample permissions with each result.
