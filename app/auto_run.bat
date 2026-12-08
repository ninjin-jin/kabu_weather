@echo off
cd /d C:\Users\sachi\Desktop\kabu_weather
py app\main.py >> data\auto_run.log 2>&1
py app/sync_cloud.py
git add .
git commit -m "auto update"
git push
