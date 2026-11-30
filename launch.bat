@echo off
cd /d "%~dp0"
python tweenloom_cli.py %*
if "%~1"=="" pause
