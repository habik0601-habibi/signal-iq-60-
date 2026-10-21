"""
signal_iq/api/main.py
-----------------------
FastAPI backend for Signal-IQ.

Endpoints
---------
POST /analyze       — Decode a base64 frame, run detection + state extraction.
GET  /signal        — Return current signal phase state.
POST /override      — Force a lane green (relayed to the edge controller).
POST /override/all-red  — Hold the intersection at all-red.
POST /override/release  — Hand control back to the AI.
GET  /metrics       — Return performance metrics (wait time, throughput, etc.).
POST /edge/report   — Edge controller status, once a second; response carries operator commands.
GET  /edge/{id}/frame/{lane} — Latest annotated camera frame from the edge (JPEG).
GET  /intersections — Online / mode / control status per intersection.
WS   /ws/live       — WebSocket stream of signal + metrics at 1-second intervals.

Run with::

    uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from contextlib import asynccontextmanager
from typing import Any

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Query, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from signal_iq.api.models import (
    AnalyzeRequest,
    AnalyzeResponse,
    EdgeReport,
    LaneDetectionInfo,
    LaneMetricsInfo,
    LaneSignalInfo,
    LiveUpdateMessage,
    MetricsResponse,
    OverrideRequest,
    OverrideResponse,
    SignalStateResponse,
)
from signal_iq.config import (
    API_WS_INTERVAL,
    DEFAULT_NUM_LANES,
    EDGE_OFFLINE_AFTER,
    INTERSECTION_ID,
    LOG_FORMAT,
    LOG_LEVEL,
)
from signal_iq.controller.rule_based_controller import SignalController
from signal_iq.controller.signal_phase import SignalPhaseManager
from signal_iq.detection.detector import VehicleDetector
from signal_iq.detection.lane_mapper import LaneMapper
from signal_iq.detection.state_extractor import StateExtractor

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(level=getattr(logging, LOG_LEVEL), format=LOG_FORMAT)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared application state — initialised at startup via lifespan
# ---------------------------------------------------------------------------

class AppState:
    """Container for long-lived singleton objects shared across requests."""

    def __init__(self) -> None:
        """Initialise all components as None; populated in ``startup``."""
        self.detector: VehicleDetector | None = None
        self.controller: SignalController | None = None
        self.phase_manager: SignalPhaseManager | None = None
        self.start_time: float = time.time()

        # Accumulated per-lane metrics (updated on each /analyze call)
        self.lane_wait_times: dict[str, float] = {f"lane_{i}": 0.0 for i in range(DEFAULT_NUM_LANES)}
        self.lane_throughput: dict[str, int] = {f"lane_{i}": 0 for i in range(DEFAULT_NUM_LANES)}
        self.lane_queue: dict[str, float] = {f"lane_{i}": 0.0 for i in range(DEFAULT_NUM_LANES)}
        self.num_lanes: int = DEFAULT_NUM_LANES

        # Active WebSocket connections
        self.ws_clients: list[WebSocket] = []

        # Edge controllers (one per intersection)
        self.edge_reports: dict[str, dict] = {}
        self.edge_seen: dict[str, float] = {}
        self.edge_first: dict[str, tuple[float, int]] = {}   # (ts, vehicles passed) when the edge came online
        self.commands: dict[str, dict] = {}
        self.frames: dict[tuple[str, str], bytes] = {}
        self.command_seq: int = 0

    def edge_online(self, iid: str) -> bool:
        return time.time() - self.edge_seen.get(iid, 0.0) < EDGE_OFFLINE_AFTER

    def issue(self, iid: str, command: dict) -> dict:
        self.command_seq += 1
        command = {**command, "id": self.command_seq, "issued": time.time()}
        self.commands[iid] = command
        return command


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan hook — initialise heavy singletons on startup."""
    logger.info("Signal-IQ API starting up …")
    app_state.detector = VehicleDetector()
    app_state.controller = SignalController()
    app_state.phase_manager = SignalPhaseManager(num_lanes=DEFAULT_NUM_LANES)
    app_state.start_time = time.time()

    # Start background WebSocket broadcast task
    broadcast_task = asyncio.create_task(_ws_broadcast_loop())
    logger.info("Signal-IQ API ready.")
    yield
    # Shutdown
    broadcast_task.cancel()
    try:
        await broadcast_task
    except asyncio.CancelledError:
        pass
    logger.info("Signal-IQ API shut down.")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Signal-IQ API",
    description=(
        "AI-driven adaptive traffic signal control system. "
        "Provides real-time vehicle detection, signal control, and monitoring."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helper: decode base64 frame to numpy array
# ---------------------------------------------------------------------------

def _decode_frame(b64_str: str) -> np.ndarray:
    """
    Decode a base64-encoded image string into a BGR numpy array.

    Parameters
    ----------
    b64_str : str
        Raw base64 string (no data-URI prefix; stripped by Pydantic validator).

    Returns
    -------
    np.ndarray
        BGR image as used by OpenCV.

    Raises
    ------
    HTTPException
        HTTP 400 if the string cannot be decoded as a valid image.
    """
    try:
        img_bytes = base64.b64decode(b64_str)
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("imdecode returned None — not a valid image.")
        return frame
    except Exception as exc:
        logger.error("Frame decode failed: %s", exc)
        raise HTTPException(status_code=400, detail=f"Invalid image data: {exc}") from exc


# ---------------------------------------------------------------------------
# Edge state -> dashboard message
# ---------------------------------------------------------------------------

def _edge_lane_metrics(report: dict) -> dict[str, LaneMetricsInfo]:
    return {
        k: LaneMetricsInfo(
            avg_wait_time=float(v.get("avg_wait") or 0.0),
            throughput=int(v.get("passed") or 0),
            queue_length=float(v.get("queue") or 0.0),
            count=float(v.get("count") or 0.0),
        )
        for k, v in report["lanes"].items()
    }


def _edge_status(iid: str) -> dict[str, Any]:
    report = app_state.edge_reports.get(iid)
    if report is None or not app_state.edge_online(iid):
        return {"online": False, "last_seen": app_state.edge_seen.get(iid)}
    keys = ("mode", "perception", "output", "policy", "control", "phase", "green_lane",
            "decision", "decisions", "hour", "hardware")
    status = {k: report.get(k) for k in keys}
    status["online"] = True
    status["frames"] = sorted(lane for (i, lane) in app_state.frames if i == iid)
    return status


def _live_message(iid: str) -> LiveUpdateMessage:
    """Real edge state when an edge is reporting; otherwise the standalone demo phase manager."""
    edge = _edge_status(iid)
    if edge["online"]:
        report = app_state.edge_reports[iid]
        signal_state = {k: LaneSignalInfo(**v) for k, v in report["signal_state"].items()}
        lane_metrics = _edge_lane_metrics(report)
    else:
        if app_state.phase_manager is not None:
            app_state.phase_manager.tick(API_WS_INTERVAL)
            raw_state = app_state.phase_manager.get_current_state()
        else:
            raw_state = {}
        signal_state = {k: LaneSignalInfo(signal=v["signal"], remaining=v["remaining"]) for k, v in raw_state.items()}
        lane_metrics = {
            k: LaneMetricsInfo(
                avg_wait_time=app_state.lane_wait_times.get(k, 0.0),
                throughput=app_state.lane_throughput.get(k, 0),
                queue_length=app_state.lane_queue.get(k, 0.0),
            )
            for k in raw_state
        }
    return LiveUpdateMessage(timestamp=time.time(), signal_state=signal_state,
                             lane_metrics=lane_metrics, edge=edge)


# ---------------------------------------------------------------------------
# Background WebSocket broadcast loop
# ---------------------------------------------------------------------------

async def _ws_broadcast_loop() -> None:
    """
    Broadcast a :class:`~signal_iq.api.models.LiveUpdateMessage` to all
    connected WebSocket clients every ``API_WS_INTERVAL`` seconds.
    """
    while True:
        await asyncio.sleep(API_WS_INTERVAL)

        if not app_state.ws_clients:
            continue

        payload = _live_message(INTERSECTION_ID).model_dump_json()

        dead: list[WebSocket] = []
        for ws in list(app_state.ws_clients):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            app_state.ws_clients.remove(ws)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.post("/analyze", response_model=AnalyzeResponse, summary="Analyse a video frame")
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    Decode a base64 image frame, run vehicle detection and state extraction,
    and return per-lane traffic metrics.

    The result is also fed into the signal controller to update green-time
    allocations and advance the phase manager.

    **Request body**: ``AnalyzeRequest``  
    **Response**: ``AnalyzeResponse``
    """
    frame = _decode_frame(request.image_b64)
    h, w = frame.shape[:2]
    num_lanes = request.num_lanes

    # Ensure app_state components are initialised
    if app_state.detector is None or app_state.phase_manager is None or app_state.controller is None:
        raise HTTPException(status_code=503, detail="Server components not yet initialised.")

    # Detection → lane mapping → state extraction
    detections = app_state.detector.detect(frame)
    mapper = LaneMapper(frame_width=w, frame_height=h, num_lanes=num_lanes)
    lane_dets = mapper.assign(detections)
    extractor = StateExtractor(frame_height=h)
    state = extractor.extract(lane_dets)

    # Update controller & phase manager
    green_times = app_state.controller.decide(state)
    app_state.phase_manager.set_green_times(green_times)

    # Update internal metrics
    for lane_key, info in state.items():
        app_state.lane_queue[lane_key] = float(info.get("queue_length", 0))

    # Build response
    lanes_resp = {
        k: LaneDetectionInfo(
            count=v["count"],
            density=v["density"],
            queue_length=v["queue_length"],
        )
        for k, v in state.items()
    }
    total = sum(v["count"] for v in state.values())
    return AnalyzeResponse(lanes=lanes_resp, total_vehicles=total, frame_width=w, frame_height=h)


@app.get("/signal", response_model=SignalStateResponse, summary="Get current signal state")
async def get_signal() -> SignalStateResponse:
    """
    Return the current traffic signal phase state for all lanes.

    **Response**: ``SignalStateResponse``
    """
    if app_state.edge_online(INTERSECTION_ID):
        raw = app_state.edge_reports[INTERSECTION_ID]["signal_state"]
        green = next((k for k, v in raw.items() if v["signal"] == "GREEN"), None)
        return SignalStateResponse(lanes={k: LaneSignalInfo(**v) for k, v in raw.items()},
                                   current_green_lane=green, cycle_count=0)

    if app_state.phase_manager is None:
        raise HTTPException(status_code=503, detail="Phase manager not initialised.")

    raw = app_state.phase_manager.get_current_state()
    lanes_resp = {
        k: LaneSignalInfo(signal=v["signal"], remaining=v["remaining"])
        for k, v in raw.items()
    }
    green_lane = next(
        (k for k, v in raw.items() if v["signal"] == "GREEN"), None
    )
    return SignalStateResponse(
        lanes=lanes_resp,
        current_green_lane=green_lane,
        cycle_count=app_state.phase_manager.cycle_count,
    )


@app.post("/override", response_model=OverrideResponse, summary="Force a lane green")
async def override(request: OverrideRequest, intersection_id: str = Query(INTERSECTION_ID)) -> OverrideResponse:
    """
    Grant green to the specified lane, overriding the AI.  When an edge
    controller is online the command is relayed to it (it still runs the
    yellow / all-red clearance); otherwise the standalone demo phase manager
    is switched directly.
    """
    if app_state.edge_online(intersection_id):
        lane_idx = int(request.lane_id.split("_")[1])
        if lane_idx >= DEFAULT_NUM_LANES:
            raise HTTPException(status_code=400, detail=f"lane_id '{request.lane_id}' out of range.")
        app_state.issue(intersection_id, {"type": "force", "lane": lane_idx, "duration": request.duration,
                                          "expires": time.time() + request.duration})
        logger.warning("Override relayed to edge %s: %s green for %ds.", intersection_id, request.lane_id, request.duration)
        return OverrideResponse(success=True, lane_id=request.lane_id, duration=request.duration,
                                message=f"{request.lane_id} forced GREEN for {request.duration} seconds (via edge).")

    if app_state.phase_manager is None:
        raise HTTPException(status_code=503, detail="Phase manager not initialised.")

    try:
        lane_idx = int(request.lane_id.split("_")[1])
    except (IndexError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid lane_id '{request.lane_id}'.") from exc

    if lane_idx >= app_state.phase_manager.num_lanes:
        raise HTTPException(
            status_code=400,
            detail=f"lane_id '{request.lane_id}' out of range (0–{app_state.phase_manager.num_lanes-1}).",
        )

    app_state.phase_manager.force_green(lane_idx, request.duration)
    logger.warning("Manual override: %s green for %ds.", request.lane_id, request.duration)

    return OverrideResponse(
        success=True,
        lane_id=request.lane_id,
        duration=request.duration,
        message=f"{request.lane_id} forced GREEN for {request.duration} seconds.",
    )


@app.post("/override/all-red", summary="Hold the intersection at all-red")
async def override_all_red(intersection_id: str = Query(INTERSECTION_ID)) -> dict[str, Any]:
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    cmd = app_state.issue(intersection_id, {"type": "all_red"})
    logger.warning("ALL-RED hold issued to %s.", intersection_id)
    return {"success": True, "command": cmd}


@app.post("/override/release", summary="Return control to the AI")
async def override_release(intersection_id: str = Query(INTERSECTION_ID)) -> dict[str, Any]:
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    cmd = app_state.issue(intersection_id, {"type": "auto"})
    logger.info("Control returned to AI at %s.", intersection_id)
    return {"success": True, "command": cmd}


@app.post("/edge/report", summary="Edge controller status report")
async def edge_report(report: EdgeReport) -> dict[str, Any]:
    """Store the edge's latest state; reply with the operator command it should follow."""
    iid = report.intersection_id
    data = report.model_dump()
    for lane, b64 in data.pop("frames", {}).items():
        if b64:
            try:
                app_state.frames[(iid, lane)] = base64.b64decode(b64)
            except ValueError:
                pass
    if not app_state.edge_online(iid):
        passed = sum(int(v.get("passed") or 0) for v in data["lanes"].values())
        app_state.edge_first[iid] = (time.time(), passed)
    app_state.edge_reports[iid] = data
    app_state.edge_seen[iid] = time.time()

    cmd = app_state.commands.get(iid)
    if cmd and cmd.get("type") == "force" and time.time() > cmd.get("expires", 0):
        cmd = None
        app_state.commands.pop(iid, None)
    return {"command": cmd}


@app.get("/edge/{intersection_id}/frame/{lane}", summary="Latest annotated camera frame")
async def edge_frame(intersection_id: str, lane: str) -> Response:
    data = app_state.frames.get((intersection_id, lane))
    if data is None or not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=404, detail="No frame available.")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/intersections", summary="Status of every intersection that has reported")
async def intersections_status() -> dict[str, Any]:
    return {iid: _edge_status(iid) for iid in app_state.edge_seen}


@app.get("/metrics", response_model=MetricsResponse, summary="Get performance metrics")
async def get_metrics() -> MetricsResponse:
    """
    Return aggregate traffic performance metrics across all lanes.

    **Response**: ``MetricsResponse``
    """
    if app_state.edge_online(INTERSECTION_ID):
        lanes_edge = _edge_lane_metrics(app_state.edge_reports[INTERSECTION_ID])
        t0, passed0 = app_state.edge_first[INTERSECTION_ID]
        passed = sum(m.throughput for m in lanes_edge.values())
        hours = max(time.time() - t0, 60.0) / 3600.0
        return MetricsResponse(
            lanes=lanes_edge,
            global_avg_wait=round(sum(m.avg_wait_time for m in lanes_edge.values()) / max(len(lanes_edge), 1), 1),
            global_throughput=int((passed - passed0) / hours),
            uptime_seconds=round(time.time() - app_state.start_time, 1),
        )

    num_lanes = app_state.num_lanes
    lanes_resp: dict[str, LaneMetricsInfo] = {}
    for i in range(num_lanes):
        k = f"lane_{i}"
        lanes_resp[k] = LaneMetricsInfo(
            avg_wait_time=round(app_state.lane_wait_times.get(k, 0.0), 2),
            throughput=app_state.lane_throughput.get(k, 0),
            queue_length=round(app_state.lane_queue.get(k, 0.0), 2),
        )

    global_wait = (
        sum(app_state.lane_wait_times.values()) / num_lanes if num_lanes else 0.0
    )
    global_throughput = sum(app_state.lane_throughput.values())
    uptime = time.time() - app_state.start_time

    return MetricsResponse(
        lanes=lanes_resp,
        global_avg_wait=round(global_wait, 2),
        global_throughput=global_throughput,
        uptime_seconds=round(uptime, 1),
    )


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket) -> None:
    """
    WebSocket endpoint that streams signal state and lane metrics every second.

    **Protocol**: Client connects; server sends JSON :class:`LiveUpdateMessage`
    objects at ``API_WS_INTERVAL`` second intervals until the client disconnects.
    """
    await websocket.accept()
    app_state.ws_clients.append(websocket)
    logger.info("WebSocket client connected. Total: %d", len(app_state.ws_clients))
    try:
        while True:
            # Keep connection alive — client can send pings; we ignore data
            data = await websocket.receive_text()
            logger.debug("WS received: %s", data[:80])
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    finally:
        if websocket in app_state.ws_clients:
            app_state.ws_clients.remove(websocket)


@app.get("/health", summary="Health check")
async def health() -> dict[str, Any]:
    """Return a simple health check response."""
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - app_state.start_time, 1),
        "version": app.version,
    }
