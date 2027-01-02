# Connect a campus drill client

The standalone ARM64 preview uses fictional data and has no network or location permissions. A configured client is a separate build. Use a dedicated Firebase test project. Do not distribute debug builds as a production app.

## 1. Register Android

In the [Firebase console](https://console.firebase.google.com/), create a project, then use **Add app → Android**. Register exactly `com.sentriq.sentriq_citizen`. Download `google-services.json`. For local builds place it in `citizen_app/android/app/`. The Gradle plugin and Messaging dependency are already configured. In Project settings → Cloud Messaging, confirm that Firebase Cloud Messaging API (V1) is enabled.

## 2. Configure the backend privately

Use a dedicated service account authorized to send FCM messages in this project. If your organization permits JSON keys, obtain the server key from Project settings → Service accounts → Generate new private key. Keep the downloaded private JSON outside this repository, the Android app, GitHub and chat. Restrict filesystem access. The Android client JSON is a different file. Run in Windows PowerShell from the repository root after following the README database setup.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-push.txt
$env:DRILL_PUSH_CREDENTIALS="C:\SentriQ-private\firebase-admin.json"
$env:DRILL_PUSH_TOPIC="festival_demo_2027"
$env:CITIZEN_DRILL_ORG="Default"
$env:CITIZEN_DRILL_EVENT="Festival"
$env:HOSTS="localhost,127.0.0.1,drills.example.org"
python -m uvicorn app:app
```

Replace the example hostname with your approved HTTPS host and the event labels with exact Command values. Use a trusted HTTPS reverse proxy on an access-controlled network. Keep the operator console private. A phone cannot reach your computer through its own localhost. Keep location request bodies out of logs. A topic name is public to anyone with the build. Only generic refresh messages travel via FCM.

## 3. Build the campus APK

For GitHub Actions open repository **Settings → Secrets and variables → Actions**. Add repository secret FIREBASE_ANDROID_JSON with the full Android client JSON only. Add variables SENTRIQ_API with the HTTPS origin and DRILL_PUSH_TOPIC with the matching topic. Select **Actions → Console checks → Run workflow → main**. Download SentriQ-campus-debug from Artifacts after a successful run. Automatic runs only generate SentriQ-offline-preview. The workflow builds debug packages using the Android application ID, so uninstall an earlier debug build if the signing key changed.

Alternatively use Flutter 3.50.4 and Android Studio locally.

```powershell
cd citizen_app
flutter doctor -v
flutter pub get --enforce-lockfile
flutter test
flutter build apk --debug --dart-define=SENTRIQ_API=https://drills.example.org --dart-define=DRILL_PUSH_TOPIC=festival_demo_2027
```

The file is `build/app/outputs/flutter-apk/app-debug.apk`. Use a test phone with Google Play services.

## 4. Confirm receipt and revocation

Select the language, enable notifications and grant permission. Put the app in the background. In Command create a mapped zone in the configured event and approve a translated test alert. Provider acceptance confirms submission only. Verify the phone receives a generic update. Open the app and check a point inside the zone, then one outside. Cancel the alert and check again. Disable notifications, publish another test and verify no notification appears. Record phone model, Android version, build commit and results without collecting coordinates. If no update arrives, compare project IDs and topics, check notification permissions and inspect backend delivery status.

Official setup references: [Android](https://firebase.google.com/docs/android/setup), [Admin SDK](https://firebase.google.com/docs/admin/setup), [FCM HTTP v1](https://firebase.google.com/docs/cloud-messaging/send/v1-api).
