@echo off
cd /d "%~dp0"
python openblend_cli.py %*
if "%~1"=="" pause
