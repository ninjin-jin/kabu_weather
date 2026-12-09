@echo off
cd /d C:\Users\sachi\Desktop\kabu_weather
py app\main.py >> data\auto_run.log 2>&1
if errorlevel 1 exit /b 0
py -B app\run_daily_prob_monitor.py >> data\auto_run.log 2>&1
if errorlevel 1 exit /b 0
if errorlevel 1 exit /b 0
py -B app\run_daily_prob_monitor.py >> data\auto_run.log 2>&1
if errorlevel 1 exit /b 0
py app/sync_cloud.py
git add .
git commit -m "auto update"
git push
