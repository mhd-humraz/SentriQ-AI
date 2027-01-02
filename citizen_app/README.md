# SentriQ Citizen · Phase 7 prototype

This guest app is for **controlled local drills only**. It uses manual latitude and longitude inputs, explicit consent per check and English, Malayalam and Hindi interface/message support. It neither polls in the background nor requests GPS permission. Results clear on consent withdrawal, input changes, or after 30 seconds; individual expired results are removed. Recheck to observe cancellation. No result is a safety guarantee.

## Configure a local drill

In the API terminal (PowerShell), opt in to exactly one organization and event:

```powershell
$env:CITIZEN_DRILL_ORG="Default"
$env:CITIZEN_DRILL_EVENT="Festival"
python -m uvicorn app:app
```

Create an event zone and an explicitly labeled drill alert in Command. An administrator approves the alert. The guest API sends only active, matching drill messages; it accepts a location only after consent and does not write it to the database. Keep request body logging disabled. The server operator must review all messages before approving.

## Run Flutter

Install Flutter, Android Studio and the Android SDK locally. From this directory, generate the Android wrapper if it is not present:

```sh
flutter create --platforms=android --org com.sentriq --project-name sentriq_citizen .
flutter pub get
flutter analyze
flutter test
flutter run --dart-define=SENTRIQ_API=https://your-authorized-drill-server.example
```

Allow the Android INTERNET permission in the main manifest if the generated wrapper does not include it. For local emulator-only experiments, configure a debug-only network security exception, include 10.0.2.2 in the API HOSTS setting, and supply `--dart-define=SENTRIQ_API=http://10.0.2.2:8000 --dart-define=ALLOW_LOCAL_HTTP=true`. Do not enable cleartext in release builds. A physical device requires a reachable approved HTTPS endpoint.

There is no location tracking, emergency dispatch, public push notification, map guidance or automatic routing. The deployment must remain local or access-controlled until rate limiting, audited translations, device testing and privacy review are completed.
