@echo off
cd /d "%~dp0"
setlocal

set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
  where py >nul 2>nul
  if errorlevel 1 (
    echo Python was not found on PATH. Install Python 3 from python.org, then retry.
    pause
    exit /b 1
  )
  set "PY=py -3"
)

netstat -ano | findstr ":8765" | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
  echo OpenBlend is already running. Opening it in your browser...
  start "" http://127.0.0.1:8765/
  timeout /t 3 >nul
  exit /b 0
)

echo Starting OpenBlend at http://127.0.0.1:8765/
echo Keep this window open. Press Ctrl+C to stop the app.
echo.
%PY% web_app.py
echo.
echo The app stopped. If you saw an error, take a screenshot of this window.
pause
