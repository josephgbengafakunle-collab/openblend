@echo off
start "" http://127.0.0.1:8765/
echo Opened http://127.0.0.1:8765/ in your browser.
echo If the page does not load, run launch_web.bat first.
timeout /t 3 >nul
