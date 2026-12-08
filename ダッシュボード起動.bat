@echo off
cd /d "%~dp0"
start /min "kabu_weather_server" py -m streamlit run app\dashboard.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
