# ==============================================================================
# HUMEEN OS — SINGLE-CLICK UNIFIED DEMO LAUNCHER
# Starts MySQL, Redis, FastAPI Backend, and Vite Frontend concurrently
# ==============================================================================

Write-Host "`n=================================================================" -ForegroundColor Cyan
Write-Host "   HUMEEN OS — UNIFIED ENTERPRISE ERP DEMO LAUNCHER" -ForegroundColor Cyan
Write-Host "=================================================================`n" -ForegroundColor Cyan

$BackendDir = "C:\deepak\coding\HUSEEM AI Company\backend"
$FrontendDir = "C:\deepak\coding\HUSEEM AI Company\frontend"
$PythonExe = "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe"

# 1. Start MySQL 8.4 if not already running
Write-Host "[1/4] Checking MySQL 8.4 Server..." -ForegroundColor Yellow
$mysqlPort = Get-NetTCPConnection -LocalPort 3306 -ErrorAction SilentlyContinue
if (-not $mysqlPort) {
    Write-Host "      Starting MySQL console process..." -ForegroundColor Gray
    Start-Process "powershell.exe" -ArgumentList "-NoExit", "-Command", "title 'MySQL 8.4 Server (HUMEEN)'; & 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe' --defaults-file='C:\ProgramData\MySQL\MySQL Server 8.4\my.ini' --console" -WindowStyle Minimized
    Start-Sleep -Seconds 2
} else {
    Write-Host "      MySQL already active on port 3306." -ForegroundColor Green
}

# 2. Start Redis Server if not already running
Write-Host "[2/4] Checking Redis Server..." -ForegroundColor Yellow
$redisPort = Get-NetTCPConnection -LocalPort 6379 -ErrorAction SilentlyContinue
$redisPath = "C:\Users\skdee\AppData\Local\Microsoft\WinGet\Packages\taizod1024.redis-windows-fork_Microsoft.Winget.Source_8wekyb3d8bbwe\redis-server.exe"
if (-not $redisPort -and (Test-Path $redisPath)) {
    Write-Host "      Starting Redis Server..." -ForegroundColor Gray
    Start-Process "powershell.exe" -ArgumentList "-NoExit", "-Command", "title 'Redis Server (HUMEEN)'; & '$redisPath'" -WindowStyle Minimized
    Start-Sleep -Seconds 1
} else {
    Write-Host "      Redis active on port 6379." -ForegroundColor Green
}

# 3. Start FastAPI Backend Server
Write-Host "[3/4] Launching FastAPI Backend on http://127.0.0.1:8000..." -ForegroundColor Yellow
Start-Process "powershell.exe" -ArgumentList "-NoExit", "-Command", "title 'FastAPI Backend (HUMEEN)'; cd '$BackendDir'; & '$PythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

# 4. Start Vite Frontend Server
Write-Host "[4/4] Launching Vite Frontend on http://localhost:5173..." -ForegroundColor Yellow
Start-Process "powershell.exe" -ArgumentList "-NoExit", "-Command", "title 'Vite Frontend (HUMEEN)'; cd '$FrontendDir'; npm run dev"

Start-Sleep -Seconds 3

Write-Host "`n-----------------------------------------------------------------" -ForegroundColor Green
Write-Host "  HUMEEN OS IS RUNNING!" -ForegroundColor Green
Write-Host "  Open your browser at: http://localhost:5173" -ForegroundColor White
Write-Host "  Founder Login:        founder@humeen.com / founder12345" -ForegroundColor Yellow
Write-Host "-----------------------------------------------------------------`n" -ForegroundColor Green

# Open browser automatically
Start-Process "http://localhost:5173"
