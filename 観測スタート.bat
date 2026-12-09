@echo off
cd /d "%~dp0"
py app\main.py
if not errorlevel 1 py -B app\run_daily_prob_monitor.py
if not errorlevel 1 py -B app\run_daily_prob_monitor.py
echo.
pause
