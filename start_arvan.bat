@echo off
setlocal
cd /d "%~dp0"
title ARVAN AI - MT5 Read-Only Bridge

echo ============================================
echo       ARVAN AI - MT5 Local Bridge
echo       Read-only mode - NO ORDERS
echo ============================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python launcher ^(py^) was not found.
  echo Install Python for Windows, then run this file again.
  pause
  exit /b 1
)

if not exist "backend\requirements.txt" (
  echo ERROR: backend\requirements.txt is missing.
  echo Run this launcher from the extracted project folder.
  pause
  exit /b 1
)

echo Installing or checking required packages...
py -m pip install -r backend\requirements.txt
if errorlevel 1 (
  echo ERROR: Dependency installation failed.
  pause
  exit /b 1
)

echo.
echo Starting API on localhost only: http://127.0.0.1:8000
echo API docs: http://127.0.0.1:8000/docs
echo Keep MetaTrader 5 open and logged in.
echo Press CTRL+C in this window to stop the service.
echo.
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

if errorlevel 1 (
  echo.
  echo API stopped with an error. Check MT5, dependencies, and console output.
  pause
)
endlocal
