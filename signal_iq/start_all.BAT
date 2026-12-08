@echo off
REM Signal-IQ demo launcher
REM   start_all.BAT                    everything: two simulated junctions and the camera junction
REM   start_all.BAT sumo night         the same, with the first simulated junction on another period
REM   start_all.BAT sumo morning_rush gui   also open sumo-gui for the first simulated junction
REM   start_all.BAT video              only the camera junction (shadow mode on signal_iq\videos, N E S W)
REM Open the dashboard's "Live junction" page: "Simulated traffic" shows int-001 / int-002 from above
REM (send an ambulance from there), "Real junction footage" shows cam-001 with YOLO detections.
REM Dashboard sign-in: demo accounts are listed in DEFAULT_USERS in signal_iq\config.py.
title Signal-IQ - Starting All Services

set PKG=%~dp0
set ROOT=%PKG%..
set PY=%PKG%venv\Scripts\python.exe
set MODE=%1
if "%MODE%"=="" set MODE=sumo
set PROFILE=%2
if "%PROFILE%"=="" set PROFILE=morning_rush
set GUI=
if /i "%3"=="gui" set GUI=--gui
set VIDEOS=signal_iq\videos\road_north.mp4 signal_iq\videos\road_east.mp4 signal_iq\videos\road_south.mp4 signal_iq\videos\road_west.mp4

echo Starting central server (FastAPI) ...
start "Signal-IQ Server" cmd /k "cd /d "%ROOT%" && "%PY%" -m uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000"
timeout /t 6 /nobreak >nul

if /i "%MODE%"=="video" goto camera
echo Starting simulated junctions (SUMO, %PROFILE%) ...
start "Signal-IQ Edge int-001" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --id int-001 --sumo %PROFILE% --policy rl %GUI%"
start "Signal-IQ Edge int-002" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --id int-002 --sumo isb_daytime --profiles signal_iq\data\islamabad_profiles.json"

:camera
echo Starting camera junction (recorded footage, shadow mode) ...
start "Signal-IQ Edge cam-001" cmd /k "cd /d "%ROOT%" && "%PY%" -m signal_iq.edge.edge_runner --id cam-001 --video %VIDEOS% --yolo signal_iq\models\yolov8n_bmd45.pt"

echo Starting dashboard ...
start "Signal-IQ Dashboard" cmd /k "cd /d "%PKG%frontend" && npm start"

echo.
echo  Server:    http://localhost:8000/docs
echo  Dashboard: http://localhost:3000  (Live junction page)
echo.
pause
