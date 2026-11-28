# PRGuard single-command startup script for Windows PowerShell
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "Starting PRGuard FastAPI backend on http://localhost:8000 ..." -ForegroundColor Cyan
$backend = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "backend.server:app", "--host", "127.0.0.1", "--port", "8000" -PassThru

Write-Host "Starting PRGuard React frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Set-Location "$PSScriptRoot\..\frontend"
npm run dev
