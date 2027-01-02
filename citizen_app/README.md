# SentriQ Citizen · Phase 7 prototype

This guest app is for **controlled local drills only**. It supports one-time Android device location or manual coordinates, explicit consent per check and English, Malayalam and Hindi interface/message support. On Android 11+ the device location button requests permission and fills the form locally. Review coordinates before consenting. A timeout or denial leaves manual entry available. Approximate positions can put a user on the wrong side of a small zone boundary. Results clear on consent withdrawal, input changes, or after 30 seconds; individual expired results are removed. Recheck to observe cancellation. No result is a safety guarantee.

## Configure a local drill

In the API terminal (PowerShell), opt in to exactly one organization and event:

```powershell
$env:CITIZEN_DRILL_ORG="Default"
$env:CITIZEN_DRILL_EVENT="Festival"
python -m uvicorn app:app
```

Create an event zone and an explicitly labeled drill alert in Command. An administrator approves the alert. The guest API sends only active, matching drill messages; it accepts a location only after consent and does not write it to the database. Keep request body logging disabled. The server operator must review all messages before approving.

## Run Flutter

Install Flutter, Android Studio and the Android SDK locally. Use Flutter 3.50.4 and run from this directory:

```sh
flutter pub get --enforce-lockfile
flutter analyze
flutter test
flutter run --dart-define=SENTRIQ_API=https://your-authorized-drill-server.example
```

For local emulator-only experiments, configure a debug-only network security exception, include 10.0.2.2 in the API HOSTS setting, and supply `--dart-define=SENTRIQ_API=http://10.0.2.2:8000 --dart-define=ALLOW_LOCAL_HTTP=true`. Do not enable cleartext in release builds. A physical device requires a reachable approved HTTPS endpoint.

There is no location tracking, emergency dispatch, public push notification, map guidance or automatic routing. The deployment must remain local or access-controlled until rate limiting, audited translations, device testing and privacy review are completed.

## Dependency recovery

If Dart encounters a TLS error while system curl can reach pub.dev, use Python 3.12 with PyYAML installed and run `python restore_cache.py`, then `flutter pub get --offline`. The helper verifies each new package archive against the checked-in lockfile before extraction. It only restores app packages. Flutter SDK artifacts and Android Gradle dependencies require their own caches. Keep TLS verification enabled. The debug APK is for controlled testing only.
