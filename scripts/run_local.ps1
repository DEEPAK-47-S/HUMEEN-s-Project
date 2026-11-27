# =============================================================================
# HUMEEN OS - Local Development & Server Launcher (PowerShell)
# =============================================================================
$ErrorActionPreference = "Stop"
$projRoot = "C:\deepak\coding\HUSEEM AI Company"
$backendDir = Join-Path $projRoot "backend"
$frontendDir = Join-Path $projRoot "frontend"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " Starting HUMEEN OS (FastAPI + MySQL/SQLite + React Vite)       " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Check Python executable
$pythonExe = "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe"
if (-Not (Test-Path $pythonExe)) {
    $pythonExe = "python.exe"
}

Write-Host "`n[1/4] Checking and seeding database..." -ForegroundColor Yellow
Set-Location $backendDir
& $pythonExe seed.py

# 2. Launch FastAPI Backend
Write-Host "`n[2/4] Starting FastAPI backend on http://localhost:8000..." -ForegroundColor Yellow
$backendProcess = Start-Process -FilePath $pythonExe -ArgumentList "-m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload" -WorkingDirectory $backendDir -PassThru

# 3. Launch React Frontend
Write-Host "`n[3/4] Starting React Vite frontend on http://localhost:5173..." -ForegroundColor Yellow
Set-Location $frontendDir
$frontendProcess = Start-Process -FilePath "npm.cmd" -ArgumentList "run dev" -WorkingDirectory $frontendDir -PassThru

# 4. Summary Output
Start-Sleep -Seconds 3
Write-Host "`n=================================================================" -ForegroundColor Green
Write-Host " ✅ HUMEEN OS IS RUNNING LOCALLY!                               " -ForegroundColor Green
Write-Host "=================================================================" -ForegroundColor Green
Write-Host "  • Frontend UI:       http://localhost:5173" -ForegroundColor White
Write-Host "  • Backend API Docs:  http://localhost:8000/docs" -ForegroundColor White
Write-Host "  • Healthcheck:       http://localhost:8000/health" -ForegroundColor White
Write-Host "`n  Default Logins:" -ForegroundColor Gray
Write-Host "  1. Founder:          founder@humeen.com    / founder12345 (All Branches)" -ForegroundColor Cyan
Write-Host "  2. Chennai Staff:    kavitha.r@humeen.com  / humeen12345  (Chennai Only)" -ForegroundColor Cyan
Write-Host "  3. Coimbatore Staff: murugan.s@humeen.com  / humeen12345  (Coimbatore Only)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Green
Write-Host "`nPress Ctrl+C or close this window to stop both servers.`n"

# Wait on processes
try {
    Wait-Process -Id $backendProcess.Id, $frontendProcess.Id
} finally {
    Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
    Stop-Process -Id $frontendProcess.Id -ErrorAction SilentlyContinue
}
