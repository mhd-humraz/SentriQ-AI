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

## Optional event notifications

Use a dedicated Firebase test project. Register Android package `com.sentriq.sentriq_citizen` and place its client configuration in `android/app/google-services.json`. Keep service account credentials on the backend only, outside the repository. Install `python -m pip install -r requirements-push.txt` from the repository root and set DRILL_PUSH_CREDENTIALS to the absolute service account JSON path. Set DRILL_PUSH_TOPIC to a unique event topic of 8–80 letters, digits, hyphens or underscores. Supply the same value to Flutter via `--dart-define=DRILL_PUSH_TOPIC=your_test_topic`. The switch is hidden when the topic is absent.

Opting in registers the installation with Firebase. Publishing or cancelling a published drill sends a generic event-wide refresh signal with a 30-second delivery lifetime. No coordinates, alert contents or route steps are included. Topics are discoverable. Keep them free of private information. The app uses the language selected at subscription. Disable and re-enable to change notification language. Turning off suppresses messages locally and requests unsubscribe. Delivery is best effort. The dashboard shows provider acceptance or failure after saving the alert.

## Reviewed drill routes

Set DRILL_ROUTE_FILE on the server to a private UTF-8 JSON array. A campus reviewer must verify the full path, accessibility, capacity, closures and destination before enabling a card. Copy the published alert ID and expiry from the dashboard. Use Unix seconds for valid_until, no later than the alert expiry. This disabled example uses fictional labels.

```json
[{"org":"Default","event":"Festival","zone":"Hall","alert_id":"replace",
  "approved":false,"open":false,"valid_until":0,
  "steps":{"en":["Demo A","Demo B"],"ml":["മാതൃക എ","മാതൃക ബി"],"hi":["डेमो ए","डेमो बी"]}}]
```

Replace the file atomically. The first matching approved open route is shown for the requested language. Set open to false to withdraw it. Changes take effect on the next check. Existing results clear after 30 seconds or earlier expiry. There is no live obstacle detection or turn-by-turn navigation. Do not use these cards for emergencies.

## Offline widget checks

With the Linux x64 Flutter 3.50.4 SDK extracted and FLUTTER_ROOT set, run `bash test_engine.sh` from this directory after restoring dependencies. This runs each current standalone widget suite with the local engine and test fonts. Use standard Flutter CI for Android builds and asset bundling.
