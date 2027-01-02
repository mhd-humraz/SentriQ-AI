param([string]$EventName = "Festival", [string]$Organization = "Default")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$adb = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
if (!(Test-Path $adb)) { $adb = (Get-Command adb.exe).Source }
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Follow README.md to install SentriQ and create an administrator first." }
$env:CITIZEN_DRILL_ORG = $Organization
$env:CITIZEN_DRILL_EVENT = $EventName
& $adb reverse tcp:8000 tcp:8000
if ($LASTEXITCODE -ne 0) { throw "Connect one authorized test phone with USB debugging." }
try {
    Write-Host "Open http://127.0.0.1:8000 on the laptop. Use event $EventName in $Organization."
    & $python -m uvicorn app:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) { throw "The backend did not exit cleanly." }
} finally {
    & $adb reverse --remove tcp:8000
}
