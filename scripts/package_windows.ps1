$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".venv")) {
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}

New-Item -ItemType Directory -Force -Path build_outputs | Out-Null
.\.venv\Scripts\python.exe -m PyInstaller `
  --noconfirm `
  --windowed `
  --name "PQC-Hybrid-Encryptor" `
  --add-data "app\ui\style.qss;app\ui" `
  --distpath "build_outputs\dist" `
  --workpath "build_outputs\build" `
  run_app.py

Write-Host "Package complete: build_outputs\dist\PQC-Hybrid-Encryptor"
