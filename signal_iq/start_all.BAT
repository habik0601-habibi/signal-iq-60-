@echo off
REM Signal-IQ demo launcher
REM   start_all.BAT            closed-loop SUMO demo (sumo-gui), morning rush
REM   start_all.BAT sumo night closed-loop SUMO demo for another period
REM   start_all.BAT video      shadow mode on the four clips in signal_iq\videos (N E S W)
REM SUMO mode sends an ambulance through every 150 s to show emergency priority, and also starts a
REM second junction (int-002, Zero Point) on the estimated Islamabad traffic, without a GUI, so the
REM dashboard shows two live junctions.
REM Dashboard sign-in: demo accounts are listed in DEFAULT_USERS in signal_iq\config.py.
title Signal-IQ - Starting All Services

set PKG=%~dp0
set ROOT=%PKG%..
set PY=%PKG%venv\Scripts\python.exe
set MODE=%1
if "%MODE%"=="" set MODE=sumo
set PROFILE=%2
if "%PROFILE%"=="" set PROFILE=morning_rush

echo Starting central server (FastAPI) ...
start "Signal-IQ Server" cmd /k "cd /d "%ROOT%" && "%PY%" -m uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000"
timeout /t 6 /nobreak >nul

echo Starting edge controller (%MODE%) ...
if /i "%MODE%"=="video" (
  start "Signal-IQ Edge" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --video signal_iq\videos\road_north.mp4 signal_iq\videos\road_east.mp4 signal_iq\videos\road_south.mp4 signal_iq\videos\road_west.mp4 --yolo signal_iq\models\yolov8n_bmd45.pt"
) else (
  start "Signal-IQ Edge" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --sumo %PROFILE% --gui --emergency-every 150"
  start "Signal-IQ Edge 2" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --id int-002 --sumo isb_daytime --profiles signal_iq\data\islamabad_profiles.json"
)

echo Starting dashboard ...
start "Signal-IQ Dashboard" cmd /k "cd /d "%PKG%frontend" && npm start"

echo.
echo  Server:    http://localhost:8000/docs
echo  Dashboard: http://localhost:3000
echo.
pause
