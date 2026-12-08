$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
docker compose up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw "Docker Compose no pudo iniciar el proyecto. Revisa docker compose logs." }
docker compose ps
Start-Process "http://localhost:8080"
