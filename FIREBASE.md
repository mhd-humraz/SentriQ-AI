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

## USB pilot with a Windows laptop and one Android phone

Use this path in place of hosting for a supervised demonstration. Install Android SDK Platform Tools and enable USB debugging on your test phone. Only authorize your own computer. Keep the phone online for Firebase. Use test coordinates.

1. Complete sections 1 and 2 above. Before starting Uvicorn, run `python firebase_check.py` from the repo root with the four backend environment variables set. It checks project pairing and package structure locally. It never sends the key. Start Uvicorn on the default loopback address and keep it running.
2. In GitHub Actions use section 3 with SENTRIQ_API set to `http://127.0.0.1:8000`. This enables a debug-only loopback connection. Run the workflow and download and extract SentriQ-campus-debug. For local Flutter builds use `flutter build apk --debug --dart-define=SENTRIQ_API=http://127.0.0.1:8000 --dart-define=ALLOW_LOCAL_HTTP=true --dart-define=DRILL_PUSH_TOPIC=festival_demo_2027`.
3. Open PowerShell in the extracted APK folder. Connect one phone by USB and approve the prompt. Run the following commands after the device appears as authorized.

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adb devices
& $adb reverse tcp:8000 tcp:8000
& $adb install -r .\app-debug.apk
```

4. Follow section 4 to test publication and cancellation. Keep the USB cable connected. The forwarded port can also be used by other apps on the test phone. When finished run `& $adb reverse --remove tcp:8000` and disable USB debugging. For untethered use, rebuild with a phone-reachable HTTPS origin.

[Android port forwarding documentation](https://developer.android.com/develop/ui/views/layout/webapps/access-local-server)

## Registered project and manual USB build

Firebase project `sentriq-ai` has Android app **SentriQ Citizen** registered with package `com.sentriq.sentriq_citizen`. Cloud Messaging API v1 was enabled in the console. Use [Project settings](https://console.firebase.google.com/project/sentriq-ai/settings/general) to obtain the matching Android JSON.

The separate SentriQ USB ARM64 pilot uses manual coordinates with on-demand backend checks. It contains no Firebase client or GPS integration. After the Windows README setup and administrator creation, connect one authorized phone, install the USB APK and run `.\usb_pilot.ps1` in PowerShell. Open Command in the laptop browser and create a mapped zone for Festival in Default. Publish a test alert, enter the same test coordinates in the phone app and check. Cancel the alert and check again. Stop the server with Ctrl+C and disable USB debugging after testing. Use only test data on this loopback transport.

## Download through the Firebase CLI

Use this if the browser download fails. From the repo root on a trusted Windows development machine with Node, Flutter, Python and Android SDK installed, run:

```powershell
npm install -g firebase-tools
firebase login
python campus_build.py --config-only
```

Select the account with access to sentriq-ai. The helper uses the registered Android app ID, validates the downloaded JSON and writes it to the ignored app directory. It reuses an existing client file without overwriting it. Never substitute a service account file. Follow section 2 for private backend credentials and the USB pilot instructions for local transport.

```powershell
$env:DRILL_PUSH_TOPIC="festival_demo_2027"
$env:SENTRIQ_API="http://127.0.0.1:8000"
python firebase_check.py
python campus_build.py
```

For remote access set SENTRIQ_API to your authorized HTTPS origin instead. The build helper runs analysis and widget tests, builds the native debug client and checks its ZIP integrity. Device installation and actual notification receipt are separate acceptance checks.

### Windows USB drill with Firebase

Complete the README backend setup first. Install Flutter with the Android SDK,
Firebase CLI via npm, and connect one USB debugging phone. Set
`DRILL_PUSH_CREDENTIALS` in PowerShell to the absolute path of the matching
server service account JSON outside the checkout. Keep this key on the laptop.
Run `.\firebase_usb.ps1` from the repository root. This uses the existing
virtual environment and defaults to Default / Festival and festival_demo_2027.
Set DRILL_PUSH_TOPIC before running to override it.

The script signs in if the Android config is missing, checks project pairing,
asks FCM to validate a message without delivery, runs Flutter checks, builds
and installs the debug APK, then starts the loopback API over USB.
Keep the terminal open. Enable notifications in the app and verify a test
drill on the phone. Internet is still required for FCM. Ctrl+C stops the API.
