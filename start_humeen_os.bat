@echo off
setlocal
title HUMEEN OS Enterprise Runner

echo ===============================================================================
echo            HUMEEN OS - Enterprise ERP ^& OpenAI AI Agent Platform
echo ===============================================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run_local.ps1"

endlocal
pause
