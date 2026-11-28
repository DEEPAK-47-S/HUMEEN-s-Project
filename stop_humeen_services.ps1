<#
.SYNOPSIS
    Stops all HUMEEN OS Local Infrastructure & Application Services on Windows.
#>

Write-Host "Stopping HUMEEN OS Services in controlled sequence..." -ForegroundColor Yellow

# 1. Stop Celery Worker
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%celery%worker%'" | ForEach-Object {
    Write-Host "  Stopping Celery Worker (PID $($_.ProcessId))..." -ForegroundColor DarkGray
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

# 2. Stop FastAPI Backend
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%uvicorn%app.main:app%'" | ForEach-Object {
    Write-Host "  Stopping FastAPI Backend (PID $($_.ProcessId))..." -ForegroundColor DarkGray
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

# 3. Stop Vite Frontend
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%vite%'" | ForEach-Object {
    Write-Host "  Stopping Vite Frontend (PID $($_.ProcessId))..." -ForegroundColor DarkGray
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

# 4. Stop Redis
Get-Process -Name "redis-server" -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "  Stopping Redis Server (PID $($_.Id))..." -ForegroundColor DarkGray
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}

# 5. Stop MySQL
Get-Process -Name "mysqld" -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "  Stopping MySQL Server (PID $($_.Id))..." -ForegroundColor DarkGray
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}

Start-Sleep -Seconds 1
Write-Host "All HUMEEN OS services stopped." -ForegroundColor Green
