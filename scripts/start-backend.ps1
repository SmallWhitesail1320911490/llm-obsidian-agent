$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"

Set-Location $Backend

if (-not (Test-Path ".env")) {
    Copy-Item (Join-Path $Root ".env.example") ".env"
    Write-Host "Created backend\.env from .env.example. Fill ARK_API_KEY before using live chat."
}

py -m pip install -e ".[dev]"
py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
