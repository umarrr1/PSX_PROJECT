@echo off
rem Double-click to start the PSX Insight dashboard. Keep this window open.
cd /d "%~dp0"
set "PY=%USERPROFILE%\anaconda3\envs\psx\python.exe"
if not exist "%PY%" set "PY=python"
echo Starting PSX Insight... your browser will open at http://localhost:8501
"%PY%" -m streamlit run app.py --server.port 8501
pause
