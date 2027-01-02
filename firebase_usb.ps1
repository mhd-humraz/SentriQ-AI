# Run from a Windows laptop with Flutter, Firebase CLI and one authorized phone.
param([string]$EventName = "Festival", [string]$Organization = "Default")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Create the backend environment and administrator per README.md first." }
if (!$env:DRILL_PUSH_CREDENTIALS) { throw "Set DRILL_PUSH_CREDENTIALS to the absolute path of the Admin JSON outside this repository." }
$adb = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
if (!(Test-Path $adb)) { $adb = (Get-Command adb.exe).Source }
& $adb get-state
if ($LASTEXITCODE) { throw "Connect one authorized Android phone." }
$env:SENTRIQ_API = "http://127.0.0.1:8000"
if (!$env:DRILL_PUSH_TOPIC) { $env:DRILL_PUSH_TOPIC = "festival_demo_2027" }
& $python -m pip install -r requirements-push.txt
if ($LASTEXITCODE) { throw "Firebase Admin installation failed." }
if (!(Test-Path "citizen_app/android/app/google-services.json")) {
    & firebase.cmd login
    if ($LASTEXITCODE) { throw "Firebase login failed." }
}
& $python campus_build.py --config-only
if ($LASTEXITCODE) { throw "Android client configuration failed." }
& $python firebase_check.py --dry-run
if ($LASTEXITCODE) { throw "Firebase sender verification failed." }
& $python campus_build.py
if ($LASTEXITCODE) { throw "Android tests or build failed." }
& $adb install -r "citizen_app/build/app/outputs/flutter-apk/app-debug.apk"
if ($LASTEXITCODE) { throw "APK installation failed. Check the phone and signing identity." }
& "$PSScriptRoot\usb_pilot.ps1" -EventName $EventName -Organization $Organization
