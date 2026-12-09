#!/bin/bash
# Signal-IQ demo launcher for macOS / Linux (the start_all.BAT equivalent)
#   ./start_all.sh                     everything: two simulated junctions and the camera junction
#   ./start_all.sh sumo night          the same, with the first simulated junction on another period
#   ./start_all.sh sumo morning_rush gui   also open sumo-gui for the first simulated junction (needs XQuartz on macOS)
#   ./start_all.sh video               only the camera junction (shadow mode on signal_iq/videos, N E S W)
# Open the dashboard's "Live junction" page: "Simulated traffic" shows int-001 / int-002 from above
# (send an ambulance from there), "Real junction footage" shows cam-001 with YOLO detections.
# Dashboard sign-in: demo accounts are listed in DEFAULT_USERS in signal_iq/config.py.
# Each service logs to signal_iq/logs/<name>.log.  Press Ctrl+C here to stop everything.

PKG="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$PKG")"
PY="$PKG/venv/bin/python"
MODE="$(echo "${1:-sumo}" | tr '[:upper:]' '[:lower:]')"
PROFILE="${2:-morning_rush}"
GUI=""
[ "$(echo "$3" | tr '[:upper:]' '[:lower:]')" = "gui" ] && GUI="--gui"
VIDEOS="signal_iq/videos/road_north.mp4 signal_iq/videos/road_east.mp4 signal_iq/videos/road_south.mp4 signal_iq/videos/road_west.mp4"
LOGS="$PKG/logs"

if [ ! -x "$PY" ]; then
    echo "venv not found. Run ./setup_mac.sh first."
    exit 1
fi
mkdir -p "$LOGS"
cd "$ROOT"

PIDS=""
start() {  # start <name> <command...>
    local name="$1"; shift
    "$@" >"$LOGS/$name.log" 2>&1 &
    PIDS="$PIDS $!"
    echo "  $name (pid $!, log: signal_iq/logs/$name.log)"
}
kill_tree() {  # npm and uvicorn start child processes; stop those too
    local child
    for child in $(pgrep -P "$1"); do kill_tree "$child"; done
    kill "$1" 2>/dev/null
}
stop_all() {
    echo
    echo "Stopping Signal-IQ ..."
    for pid in $PIDS; do kill_tree "$pid"; done
    wait 2>/dev/null
    exit 0
}
trap stop_all INT TERM

echo "Starting central server (FastAPI) ..."
start server "$PY" -m uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000
sleep 6

if [ "$MODE" != "video" ]; then
    echo "Starting simulated junctions (SUMO, $PROFILE) ..."
    start edge-int-001 "$PY" -m signal_iq.edge.edge_runner --id int-001 --sumo "$PROFILE" --policy rl $GUI
    start edge-int-002 "$PY" -m signal_iq.edge.edge_runner --id int-002 --sumo isb_daytime --profiles signal_iq/data/islamabad_profiles.json
fi

echo "Starting camera junction (recorded footage, shadow mode) ..."
start edge-cam-001 "$PY" -m signal_iq.edge.edge_runner --id cam-001 --video $VIDEOS --yolo signal_iq/models/yolov8n_bmd45.pt

echo "Starting dashboard ..."
start dashboard bash -c "cd '$PKG/frontend' && BROWSER=none npm start"

echo
echo " Server:    http://localhost:8000/docs"
echo " Dashboard: http://localhost:3000  (Live junction page; first start takes ~30 s)"
echo
echo "Press Ctrl+C to stop all services."
wait
