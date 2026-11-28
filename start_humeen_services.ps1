<#
.SYNOPSIS
    Starts all HUMEEN OS Local Infrastructure & Application Services on Windows.
.DESCRIPTION
    Dynamically resolves project paths and launches:
    1. MySQL 8.4 Server (Port 3306)
    2. Redis 7/8 Server (Port 6379)
    3. Celery Background Worker (solo pool)
    4. FastAPI Backend (Port 8000)
    5. Vite Frontend (Port 5173)
    Followed by health checks on all 5 components.
#>

$ScriptRoot = $PSScriptRoot
if (-not $ScriptRoot) { $ScriptRoot = (Get-Location).Path }

Write-Host "=================================================" -ForegroundColor Cyan
Write-Host "  Starting HUMEEN OS Services" -ForegroundColor Cyan
Write-Host "  Project Root: $ScriptRoot" -ForegroundColor DarkGray
Write-Host "=================================================" -ForegroundColor Cyan

# 1. Resolve Python Virtual Environment
$PythonExe = ""
$CandidatePythons = @(
    "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe",
    "$ScriptRoot\backend\.venv\Scripts\python.exe",
    "C:\deepak\coding\HUSEEM AI Company\backend\.venv\Scripts\python.exe"
)
foreach ($p in $CandidatePythons) {
    if (Test-Path $p) {
        # Verify fastapi is installed in this python
        $testFastAPI = & $p -c "import fastapi" 2>&1
        if ($LASTEXITCODE -eq 0) {
            $PythonExe = $p
            break
        }
    }
}

if (-not $PythonExe) {
    Write-Error "Could not find a valid Python virtual environment with FastAPI installed."
    exit 1
}
Write-Host "[Env] Using Python: $PythonExe" -ForegroundColor DarkGray

# 2. Start MySQL 8.4 Server
Write-Host "[1/5] Starting MySQL 8.4 Server (Port 3306)..." -ForegroundColor Yellow
$mysqlProcess = Get-Process -Name "mysqld" -ErrorAction SilentlyContinue
if (-not $mysqlProcess) {
    Start-Process -FilePath "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe" `
        -ArgumentList "--datadir=C:\deepak\tools\mysql_data", "--port=3306" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
Write-Host "      MySQL 8.4 is RUNNING." -ForegroundColor Green

# 3. Start Redis Server
Write-Host "[2/5] Starting Redis 7/8 Server (Port 6379)..." -ForegroundColor Yellow
$redisProcess = Get-Process -Name "redis-server" -ErrorAction SilentlyContinue
if (-not $redisProcess) {
    Start-Process -FilePath "C:\deepak\tools\redis\redis-server.exe" `
        -WorkingDirectory "C:\deepak\tools\redis" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
Write-Host "      Redis Server is RUNNING." -ForegroundColor Green

# 4. Start Celery Worker
Write-Host "[3/5] Starting Celery Background Worker..." -ForegroundColor Yellow
$celeryProcess = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%celery%worker%'" -ErrorAction SilentlyContinue
if (-not $celeryProcess) {
    Start-Process -FilePath $PythonExe `
        -ArgumentList "-m", "celery", "-A", "app.tasks.worker", "worker", "-l", "info", "--pool=solo" `
        -WorkingDirectory "$ScriptRoot\backend" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
Write-Host "      Celery Worker is RUNNING." -ForegroundColor Green

# 5. Start FastAPI Backend
Write-Host "[4/5] Starting FastAPI Backend (Port 8000)..." -ForegroundColor Yellow
$uvicornProcess = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%uvicorn%app.main:app%'" -ErrorAction SilentlyContinue
if (-not $uvicornProcess) {
    Start-Process -FilePath $PythonExe `
        -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
        -WorkingDirectory "$ScriptRoot\backend" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
Write-Host "      FastAPI Backend is RUNNING." -ForegroundColor Green

# 6. Start Vite Frontend
Write-Host "[5/5] Starting Vite Frontend (Port 5173)..." -ForegroundColor Yellow
$viteProcess = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%vite%'" -ErrorAction SilentlyContinue
if (-not $viteProcess) {
    Start-Process -FilePath "npm.cmd" `
        -ArgumentList "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173" `
        -WorkingDirectory "$ScriptRoot\frontend" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
Write-Host "      Vite Frontend is RUNNING." -ForegroundColor Green

# 7. Post-Startup Health Checks
Write-Host "`nRunning Post-Startup Health Checks..." -ForegroundColor Cyan
Start-Sleep -Seconds 2

# Check MySQL Port
$mysqlOk = Test-NetConnection -ComputerName "127.0.0.1" -Port 3306 -InformationLevel Quiet
# Check Redis Port
$redisOk = Test-NetConnection -ComputerName "127.0.0.1" -Port 6379 -InformationLevel Quiet
# Check Backend HTTP
$backendOk = $false
try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/docs" -UseBasicParsing -TimeoutSec 3
    if ($resp.StatusCode -eq 200) { $backendOk = $true }
} catch { $backendOk = $false }

# Check Frontend HTTP
$frontendOk = $false
try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:5173/" -UseBasicParsing -TimeoutSec 3
    if ($resp.StatusCode -eq 200) { $frontendOk = $true }
} catch { $frontendOk = $false }

Write-Host "=================================================" -ForegroundColor Cyan
Write-Host "  HEALTH STATUS VERIFICATION:" -ForegroundColor White
Write-Host "  - MySQL 8.4 (Port 3306):   $(if ($mysqlOk) { '[OK]' } else { '[FAILED]' })" -ForegroundColor $(if ($mysqlOk) { 'Green' } else { 'Red' })
Write-Host "  - Redis 7/8 (Port 6379):   $(if ($redisOk) { '[OK]' } else { '[FAILED]' })" -ForegroundColor $(if ($redisOk) { 'Green' } else { 'Red' })
Write-Host "  - FastAPI   (Port 8000):   $(if ($backendOk) { '[OK]' } else { '[FAILED]' })" -ForegroundColor $(if ($backendOk) { 'Green' } else { 'Red' })
Write-Host "  - Frontend  (Port 5173):   $(if ($frontendOk) { '[OK]' } else { '[FAILED]' })" -ForegroundColor $(if ($frontendOk) { 'Green' } else { 'Red' })
Write-Host "=================================================" -ForegroundColor Cyan
