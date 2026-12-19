@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
echo ==============================================
echo ARVAN AI - Read-only MT5 API (DEMO recommended)
echo ==============================================
echo.
where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher 'py' was not found. Install Python 3.10+ and enable the launcher.
  pause
  exit /b 1
)
if not exist "backend\requirements.txt" (
  echo ERROR: backend\requirements.txt is missing. Run this file from the extracted repository.
  pause
  exit /b 1
)
echo Installing backend requirements...
py -m pip install -r "backend\requirements.txt"
if errorlevel 1 (
  echo ERROR: Dependency installation failed.
  pause
  exit /b 1
)
echo.
echo Starting API on localhost only: http://127.0.0.1:8000
echo Ensure MetaTrader 5 is open and logged into a DEMO account.
echo No trade-order endpoint is enabled in this project.
echo Press Ctrl+C to stop the API.
echo.
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
if errorlevel 1 (
  echo.
  echo ERROR: API startup failed. Check MT5 terminal and Python dependencies.
  pause
)
endlocal
