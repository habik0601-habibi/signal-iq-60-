"""
signal_iq/api/main.py
-----------------------
FastAPI backend for Signal-IQ (the central server).

Endpoints
---------
POST /auth/login    — Username + password -> signed token and role.
GET  /auth/me       — Who the token belongs to.
GET  /auth/users    — List accounts (admin).
POST /auth/users    — Create or update an account (admin).
DELETE /auth/users/{name} — Remove an account (admin).
GET/PUT /settings   — Alert thresholds and labels (read: viewer, change: admin).
POST /analyze       — Decode a base64 frame, run detection + state extraction.
GET  /signal        — Return current signal phase state.
POST /override      — Force a lane green (relayed to the edge controller).       [operator]
POST /override/all-red  — Hold the intersection at all-red.                       [operator]
POST /override/release  — Hand control back to the AI.                            [operator]
POST /emergency     — Emergency-vehicle priority green on one approach.           [operator]
POST /emergency/clear   — End emergency priority.                                 [operator]
GET  /metrics       — Network-wide metrics over every online edge (wait time, throughput, etc.).
POST /edge/report   — Edge controller status, once a second; response carries operator commands.
GET  /edge/{id}/frame/{lane} — Latest annotated camera frame from the edge (JPEG).
GET  /intersections — Online / mode / control status per intersection.
GET  /events        — Event log: operator actions, emergencies, alerts.           [viewer]
GET  /analytics     — Stored history: time series, per-approach summary, hotspot heatmap. [viewer]
GET  /export/samples.csv, /export/events.csv, /export/report.pdf                  [viewer]
WS   /ws/live?intersection_id=…  — Stream of signal + metrics + alerts for one junction, every second.

Run with::

    uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

import asyncio
import base64
import csv
import io
import logging
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Any, Optional

import cv2
import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from signal_iq.api.auth import UserStore, role_at_least
from signal_iq.api.models import (
    AnalyzeRequest,
    AnalyzeResponse,
    EdgeReport,
    EmergencyRequest,
    LaneDetectionInfo,
    LaneMetricsInfo,
    LaneRegionsRequest,
    LaneSignalInfo,
    LiveUpdateMessage,
    LoginRequest,
    MetricsResponse,
    OverrideRequest,
    OverrideResponse,
    SignalStateResponse,
    UserRequest,
)
from signal_iq.api.lane_regions import LaneRegionStore
from signal_iq.api.settings import RuntimeSettings
from signal_iq.config import (
    API_WS_INTERVAL,
    AUTH_ENABLED,
    DB_PATH,
    DB_SAMPLE_EVERY_S,
    DEFAULT_NUM_LANES,
    INTERSECTION_ID,
    LOG_FORMAT,
    LOG_LEVEL,
    SECRET_PATH,
    LANE_REGIONS_PATH,
    SETTINGS_PATH,
    USERS_PATH,
)
from signal_iq.controller.rule_based_controller import SignalController
from signal_iq.controller.signal_phase import SignalPhaseManager
from signal_iq.detection.detector import VehicleDetector
from signal_iq.detection.lane_mapper import LaneMapper
from signal_iq.detection.state_extractor import StateExtractor, density_level
from signal_iq.storage.traffic_log import EVENT_COLUMNS, SAMPLE_COLUMNS, TrafficLog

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

        # Active WebSocket connections -> the intersection each one watches
        self.ws_clients: dict[WebSocket, str] = {}

        # Edge controllers (one per intersection)
        self.edge_reports: dict[str, dict] = {}
        self.edge_seen: dict[str, float] = {}
        self.edge_first: dict[str, tuple[float, int]] = {}   # (ts, vehicles passed) when the edge came online
        self.edge_marked_online: dict[str, bool] = {}
        self.commands: dict[str, dict] = {}
        self.frames: dict[tuple[str, str], bytes] = {}
        self.command_seq: int = 0

        # Logging / alerts
        self.last_sample: dict[str, float] = {}
        self.last_decision: dict[str, float] = {}
        self.congested_since: dict[tuple[str, str], float] = {}
        self.congested: set[tuple[str, str]] = set()
        self.count_history: dict[tuple[str, str], deque] = {}   # (iid, lane) -> (ts, count), last 2 min

        # Created on first use, so importing this module (or a test) touches no files
        self._log: Optional[TrafficLog] = None
        self._users: Optional[UserStore] = None
        self._settings: Optional[RuntimeSettings] = None
        self._lanes: Optional[LaneRegionStore] = None

    @property
    def log(self) -> TrafficLog:
        if self._log is None:
            self._log = TrafficLog(DB_PATH)
        return self._log

    @property
    def users(self) -> UserStore:
        if self._users is None:
            self._users = UserStore(USERS_PATH, SECRET_PATH)
        return self._users

    @property
    def settings(self) -> RuntimeSettings:
        if self._settings is None:
            self._settings = RuntimeSettings(SETTINGS_PATH)
        return self._settings

    @property
    def lanes(self) -> LaneRegionStore:
        if self._lanes is None:
            self._lanes = LaneRegionStore(LANE_REGIONS_PATH)
        return self._lanes

    def edge_online(self, iid: str) -> bool:
        return time.time() - self.edge_seen.get(iid, 0.0) < self.settings["edge_offline_after"]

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
    app_state.users   # create demo accounts if needed
    logger.info("Traffic log: %s", app_state.log.path)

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
    version="1.1.0",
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
# Authentication
# ---------------------------------------------------------------------------

def current_user(request: Request) -> dict:
    """User behind the request's token (header ``Authorization: Bearer`` or ``?token=``)."""
    if not AUTH_ENABLED:
        return {"username": "local", "role": "admin"}
    header = request.headers.get("authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else request.query_params.get("token", "")
    user = app_state.users.verify(token) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return user


def require(role: str):
    def check(user: dict = Depends(current_user)) -> dict:
        if not role_at_least(user["role"], role):
            raise HTTPException(status_code=403, detail=f"This action needs the {role} role.")
        return user
    return check


@app.post("/auth/login", summary="Sign in")
async def login(body: LoginRequest) -> dict[str, Any]:
    role = app_state.users.check(body.username, body.password)
    if role is None:
        app_state.log.add_event(INTERSECTION_ID, "login_failed", detail=f"user={body.username}")
        raise HTTPException(status_code=401, detail="Wrong username or password.")
    app_state.log.add_event(INTERSECTION_ID, "login", user=body.username, detail=f"role={role}")
    return {"token": app_state.users.issue(body.username, role), "username": body.username, "role": role}


@app.get("/auth/me", summary="Current user")
async def me(user: dict = Depends(current_user)) -> dict[str, Any]:
    return {**user, "auth_enabled": AUTH_ENABLED}


@app.get("/auth/users", summary="List accounts")
async def list_users(user: dict = Depends(require("admin"))) -> dict[str, str]:
    return {name: u["role"] for name, u in app_state.users.users.items()}


def _admins() -> list[str]:
    return [n for n, u in app_state.users.users.items() if u["role"] == "admin"]


@app.post("/auth/users", summary="Create an account or change its password / role")
async def save_user(body: UserRequest, user: dict = Depends(require("admin"))) -> dict[str, str]:
    if body.username in _admins() and body.role != "admin" and len(_admins()) == 1:
        raise HTTPException(status_code=409, detail="Keep at least one admin account.")
    existed = body.username in app_state.users.users
    app_state.users.set_user(body.username, body.password, body.role)
    app_state.log.add_event(INTERSECTION_ID, "user_updated" if existed else "user_created", user=user["username"],
                            detail=f"{body.username} role={body.role}")
    return {name: u["role"] for name, u in app_state.users.users.items()}


@app.delete("/auth/users/{name}", summary="Remove an account")
async def delete_user(name: str, user: dict = Depends(require("admin"))) -> dict[str, str]:
    if name == user["username"]:
        raise HTTPException(status_code=409, detail="You cannot remove the account you are signed in with.")
    if name in _admins() and len(_admins()) == 1:
        raise HTTPException(status_code=409, detail="Keep at least one admin account.")
    if not app_state.users.remove_user(name):
        raise HTTPException(status_code=404, detail=f"No account named {name}.")
    app_state.log.add_event(INTERSECTION_ID, "user_removed", user=user["username"], detail=name)
    return {n: u["role"] for n, u in app_state.users.users.items()}


# ---------------------------------------------------------------------------
# System settings (FR-32): alert thresholds and labels, never signal-timing safety limits
# ---------------------------------------------------------------------------

@app.get("/settings", summary="Alert thresholds and system information")
async def get_settings(user: dict = Depends(require("viewer"))) -> dict[str, Any]:
    return {
        "settings": app_state.settings.describe(),
        "system": {
            "version": app.version,
            "auth_enabled": AUTH_ENABLED,
            "uptime_seconds": round(time.time() - app_state.start_time, 1),
            "traffic_log": str(app_state.log.path),
            "sample_every_s": DB_SAMPLE_EVERY_S,
            "edges": {iid: _edge_status(iid).get("online", False) for iid in app_state.edge_seen},
        },
    }


@app.put("/settings", summary="Change alert thresholds")
async def put_settings(changes: dict[str, Any], user: dict = Depends(require("admin"))) -> dict[str, Any]:
    before = dict(app_state.settings.values)
    try:
        after = app_state.settings.update(changes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    diff = ", ".join(f"{k} {before[k]}->{after[k]}" for k in after if after[k] != before[k])
    if diff:
        app_state.log.add_event(INTERSECTION_ID, "settings_changed", user=user["username"], detail=diff)
    return {"settings": app_state.settings.describe()}


# ---------------------------------------------------------------------------
# Helper: decode base64 frame to numpy array
# ---------------------------------------------------------------------------

def _decode_frame(b64_str: str) -> np.ndarray:
    """
    Decode a base64-encoded image string into a BGR numpy array.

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

TREND_RECENT_S, TREND_WINDOW_S = 30.0, 120.0


def _density(count: float) -> str:
    st = app_state.settings
    return density_level(count, st["density_medium_at"], st["density_high_at"])


def _trend(iid: str, lane: str) -> tuple[Optional[str], Optional[float]]:
    """Mean vehicles in the last 30 s against the 90 s before it (FR-27 trend indicator)."""
    hist = app_state.count_history.get((iid, lane))
    if not hist:
        return None, None
    now = hist[-1][0]
    recent = [c for t, c in hist if now - t <= TREND_RECENT_S]
    earlier = [c for t, c in hist if now - t > TREND_RECENT_S]
    if len(earlier) < 20 or not recent:
        return None, None            # not enough history yet
    a, b = sum(recent) / len(recent), sum(earlier) / len(earlier)
    change = round(a - b, 1)
    if abs(change) < max(1.0, 0.15 * b):
        return "steady", change
    return ("up" if change > 0 else "down"), change


def _edge_lane_metrics(report: dict, iid: Optional[str] = None) -> dict[str, LaneMetricsInfo]:
    out = {}
    for k, v in report["lanes"].items():
        count = float(v.get("count") or 0.0)
        trend, change = _trend(iid, k) if iid else (None, None)
        out[k] = LaneMetricsInfo(
            avg_wait_time=float(v.get("avg_wait") or 0.0),
            throughput=int(v.get("passed") or 0),
            queue_length=float(v.get("queue") or 0.0),
            count=count,
            density_level=_density(count),
            trend=trend,
            count_change=change,
            lanes=v.get("lanes") or None,
        )
    return out


def _edge_status(iid: str) -> dict[str, Any]:
    report = app_state.edge_reports.get(iid)
    if report is None or not app_state.edge_online(iid):
        return {"online": False, "last_seen": app_state.edge_seen.get(iid)}
    keys = ("mode", "perception", "output", "policy", "control", "phase", "green_lane",
            "decision", "decisions", "hour", "hardware", "emergency", "last_emergency", "cameras", "model", "scene")
    status = {k: report.get(k) for k in keys}
    status["online"] = True
    status["frames"] = sorted(lane for (i, lane) in app_state.frames if i == iid)
    return status


def _alerts(iid: str) -> list[dict[str, Any]]:
    """Conditions an operator should see right now, most severe first."""
    alerts: list[dict[str, Any]] = []
    if iid in app_state.edge_seen and not app_state.edge_online(iid):
        alerts.append({"level": "critical", "kind": "edge_offline",
                       "text": "Edge controller is not reporting. The junction runs on its own (or the Arduino fallback timer)."})
    report = app_state.edge_reports.get(iid) if app_state.edge_online(iid) else None
    if report:
        em = report.get("emergency")
        if em:
            alerts.append({"level": "critical", "kind": "emergency", "lane": em["lane"],
                           "text": f"Emergency priority on {em['lane']} ({em['source']}), green held {em['held_s']} s."})
        hw = report.get("hardware") or {}
        if hw.get("fault"):
            alerts.append({"level": "critical", "kind": "hardware_fault", "text": "Signal controller reports a conflict fault."})
        if hw.get("fallback"):
            alerts.append({"level": "warning", "kind": "fallback", "text": "Signal controller is on its fixed-timer fallback."})
        for i, ok in enumerate(report.get("cameras") or []):
            if not ok:
                alerts.append({"level": "warning", "kind": "camera_lost", "lane": f"lane_{i}",
                               "text": f"Camera on lane_{i} is not delivering frames; reconnecting."})
        if report.get("control") == "all_red":
            alerts.append({"level": "warning", "kind": "all_red", "text": "Operator all-red hold is active."})
    st = app_state.settings
    for (i, lane) in sorted(app_state.congested):
        if i == iid:
            alerts.append({"level": "warning", "kind": "congestion", "lane": lane,
                           "text": f"Congestion on {lane}: at least {st['congestion_queue']} stopped vehicles "
                                   f"for over {int(st['congestion_hold_s'])} s."})
    return alerts


def _live_message(iid: str) -> LiveUpdateMessage:
    """Real edge state when an edge is reporting; otherwise the standalone demo phase manager."""
    edge = _edge_status(iid)
    if edge["online"]:
        report = app_state.edge_reports[iid]
        signal_state = {k: LaneSignalInfo(**v) for k, v in report["signal_state"].items()}
        lane_metrics = _edge_lane_metrics(report, iid)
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
                             lane_metrics=lane_metrics, edge=edge, alerts=_alerts(iid))


# ---------------------------------------------------------------------------
# Traffic log: what the server records from each edge report
# ---------------------------------------------------------------------------

def _record(iid: str, data: dict) -> None:
    log, now = app_state.log, time.time()

    for ev in data.get("events") or []:
        log.add_event(iid, str(ev.get("kind", "edge_event")), ev.get("lane"), str(ev.get("detail", "")),
                      ts=float(ev.get("ts") or now))

    decision = data.get("decision")
    if decision and decision.get("at") != app_state.last_decision.get(iid):
        app_state.last_decision[iid] = decision.get("at")
        log.add_decision(float(decision.get("at") or now), iid, int(decision["approach"]),
                         bool(decision.get("keep")), str(data.get("policy")))

    if now - app_state.last_sample.get(iid, 0.0) >= DB_SAMPLE_EVERY_S:
        app_state.last_sample[iid] = now
        rows = []
        for lane, v in data["lanes"].items():
            count = float(v.get("count") or 0.0)
            rows.append((now, iid, lane, count, float(v.get("queue") or 0.0), float(v.get("avg_wait") or 0.0),
                         data["signal_state"].get(lane, {}).get("signal"), _density(count),
                         data.get("control"), data.get("policy")))
        log.add_samples(rows)

    st = app_state.settings
    for lane, v in data["lanes"].items():
        key, queue = (iid, lane), float(v.get("queue") or 0.0)
        hist = app_state.count_history.setdefault(key, deque())
        hist.append((now, float(v.get("count") or 0.0)))
        while hist and now - hist[0][0] > TREND_WINDOW_S:
            hist.popleft()
        if queue >= st["congestion_queue"]:
            start = app_state.congested_since.setdefault(key, now)
            if now - start >= st["congestion_hold_s"] and key not in app_state.congested:
                app_state.congested.add(key)
                log.add_event(iid, "congestion", lane, f"{queue:.0f} stopped vehicles for {now - start:.0f} s")
        elif queue < st["congestion_queue"] / 2:
            app_state.congested_since.pop(key, None)
            if key in app_state.congested:
                app_state.congested.discard(key)
                log.add_event(iid, "congestion_cleared", lane, f"queue down to {queue:.0f}")


def _check_edges() -> None:
    """Log edges that stopped reporting (called every second by the broadcast loop)."""
    for iid in list(app_state.edge_seen):
        if app_state.edge_marked_online.get(iid) and not app_state.edge_online(iid):
            app_state.edge_marked_online[iid] = False
            app_state.log.add_event(iid, "edge_offline",
                                    detail=f"no report for {app_state.settings['edge_offline_after']:.0f} s")
            for key in [k for k in app_state.congested if k[0] == iid]:
                app_state.congested.discard(key)
            for key in [k for k in app_state.count_history if k[0] == iid]:
                app_state.count_history.pop(key)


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
        try:
            _check_edges()
        except Exception:
            logger.exception("Edge check failed")

        if not app_state.ws_clients:
            continue

        payloads: dict[str, str] = {}       # one message per watched intersection, shared by its viewers
        dead: list[WebSocket] = []
        for ws, iid in list(app_state.ws_clients.items()):
            try:
                if iid not in payloads:
                    payloads[iid] = _live_message(iid).model_dump_json()
                await ws.send_text(payloads[iid])
            except Exception:
                dead.append(ws)
        for ws in dead:
            app_state.ws_clients.pop(ws, None)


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
            density_level=_density(v["count"]),
        )
        for k, v in state.items()
    }
    total = sum(v["count"] for v in state.values())
    return AnalyzeResponse(lanes=lanes_resp, total_vehicles=total, frame_width=w, frame_height=h)


@app.get("/signal", response_model=SignalStateResponse, summary="Get current signal state")
async def get_signal() -> SignalStateResponse:
    """Return the current traffic signal phase state for all lanes."""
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


def _lane_index(lane_id: str) -> int:
    lane_idx = int(lane_id.split("_")[1])
    if lane_idx >= DEFAULT_NUM_LANES:
        raise HTTPException(status_code=400, detail=f"lane_id '{lane_id}' out of range.")
    return lane_idx


@app.post("/override", response_model=OverrideResponse, summary="Force a lane green")
async def override(request: OverrideRequest, intersection_id: str = Query(INTERSECTION_ID),
                   user: dict = Depends(require("operator"))) -> OverrideResponse:
    """
    Grant green to the specified lane, overriding the AI.  When an edge
    controller is online the command is relayed to it (it still runs the
    yellow / all-red clearance); otherwise the standalone demo phase manager
    is switched directly.
    """
    if app_state.edge_online(intersection_id):
        lane_idx = _lane_index(request.lane_id)
        app_state.issue(intersection_id, {"type": "force", "lane": lane_idx, "duration": request.duration,
                                          "expires": time.time() + request.duration})
        app_state.log.add_event(intersection_id, "override_force", request.lane_id,
                                f"{request.duration} s", user=user["username"])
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
    app_state.log.add_event(intersection_id, "override_force", request.lane_id,
                            f"{request.duration} s (standalone demo cycle)", user=user["username"])
    logger.warning("Manual override: %s green for %ds.", request.lane_id, request.duration)

    return OverrideResponse(
        success=True,
        lane_id=request.lane_id,
        duration=request.duration,
        message=f"{request.lane_id} forced GREEN for {request.duration} seconds.",
    )


@app.post("/override/all-red", summary="Hold the intersection at all-red")
async def override_all_red(intersection_id: str = Query(INTERSECTION_ID),
                           user: dict = Depends(require("operator"))) -> dict[str, Any]:
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    cmd = app_state.issue(intersection_id, {"type": "all_red"})
    app_state.log.add_event(intersection_id, "override_all_red", user=user["username"])
    logger.warning("ALL-RED hold issued to %s.", intersection_id)
    return {"success": True, "command": cmd}


@app.post("/override/release", summary="Return control to the AI")
async def override_release(intersection_id: str = Query(INTERSECTION_ID),
                           user: dict = Depends(require("operator"))) -> dict[str, Any]:
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    cmd = app_state.issue(intersection_id, {"type": "auto"})
    app_state.log.add_event(intersection_id, "override_release", user=user["username"])
    logger.info("Control returned to AI at %s.", intersection_id)
    return {"success": True, "command": cmd}


@app.post("/emergency", summary="Emergency-vehicle priority on one approach")
async def emergency(request: EmergencyRequest, intersection_id: str = Query(INTERSECTION_ID),
                    user: dict = Depends(require("operator"))) -> dict[str, Any]:
    """For an emergency vehicle the operator has been told about (radio, call centre) or sees on camera."""
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    lane_idx = _lane_index(request.lane_id)
    cmd = app_state.issue(intersection_id, {"type": "emergency", "lane": lane_idx, "duration": request.duration,
                                            "expires": time.time() + request.duration})
    app_state.log.add_event(intersection_id, "emergency_request", request.lane_id,
                            f"{request.duration} s", user=user["username"])
    logger.warning("Emergency priority requested at %s on %s.", intersection_id, request.lane_id)
    return {"success": True, "command": cmd}


@app.post("/simulation/emergency", summary="Send a simulated ambulance into the SUMO junction")
async def simulation_emergency(request: EmergencyRequest, intersection_id: str = Query(INTERSECTION_ID),
                               user: dict = Depends(require("operator"))) -> dict[str, Any]:
    """
    Demonstration of emergency priority: the SUMO edge adds an ambulance on the chosen approach.
    The edge then treats it like a detected emergency vehicle (seen in the camera zone for 3 s ->
    priority green, held until it has crossed).
    """
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    if app_state.edge_reports.get(intersection_id, {}).get("mode") != "simulation":
        raise HTTPException(status_code=409, detail="Only a SUMO simulation edge can add an ambulance.")
    lane_idx = _lane_index(request.lane_id)
    cmd = app_state.issue(intersection_id, {"type": "spawn_emergency", "lane": lane_idx})
    app_state.log.add_event(intersection_id, "simulated_ambulance_request", request.lane_id, user=user["username"])
    return {"success": True, "command": cmd}


@app.post("/emergency/clear", summary="End emergency priority")
async def emergency_clear(intersection_id: str = Query(INTERSECTION_ID),
                          user: dict = Depends(require("operator"))) -> dict[str, Any]:
    if not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=409, detail="Edge controller is offline.")
    cmd = app_state.issue(intersection_id, {"type": "emergency_clear"})
    app_state.log.add_event(intersection_id, "emergency_clear_request", user=user["username"])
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
    if not app_state.edge_marked_online.get(iid):
        app_state.edge_marked_online[iid] = True
        app_state.log.add_event(iid, "edge_online", detail=f"{data.get('perception')} / {data.get('policy')}")
    app_state.edge_reports[iid] = data
    app_state.edge_seen[iid] = time.time()
    try:
        _record(iid, data)
    except Exception:
        logger.exception("Could not record edge report")   # logging must never block control

    cmd = app_state.commands.get(iid)
    if cmd and cmd.get("type") in ("force", "emergency") and time.time() > cmd.get("expires", 0):
        cmd = None
        app_state.commands.pop(iid, None)
    reply: dict[str, Any] = {"command": cmd}
    lanes = app_state.lanes.get(iid)
    if lanes["version"] and data.get("lane_regions_version") != lanes["version"]:
        reply["lane_regions"], reply["lane_regions_version"] = lanes["regions"], lanes["version"]
    return reply


@app.get("/lanes", summary="Lane regions drawn on each camera view")
async def get_lanes(intersection_id: str = Query(INTERSECTION_ID),
                    user: dict = Depends(require("viewer"))) -> dict[str, Any]:
    entry = app_state.lanes.get(intersection_id)
    report = app_state.edge_reports.get(intersection_id) or {}
    entry["edge_version"] = report.get("lane_regions_version") if app_state.edge_online(intersection_id) else None
    return entry


@app.put("/lanes", summary="Save the lane regions for a junction's cameras")
async def put_lanes(request: LaneRegionsRequest, intersection_id: str = Query(INTERSECTION_ID),
                    user: dict = Depends(require("operator"))) -> dict[str, Any]:
    """Polygons per approach (``lane_0``..``lane_3``), points normalised to 0-1. The edge picks them up within a second."""
    try:
        entry = app_state.lanes.save(intersection_id, request.regions)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    lanes = sum(len(v) for v in entry["regions"].values())
    app_state.log.add_event(intersection_id, "lane_regions_saved", detail=f"{lanes} lanes, version {entry['version']}",
                            user=user["username"])
    return entry


@app.get("/edge/{intersection_id}/frame/{lane}", summary="Latest annotated camera frame")
async def edge_frame(intersection_id: str, lane: str) -> Response:
    data = app_state.frames.get((intersection_id, lane))
    if data is None or not app_state.edge_online(intersection_id):
        raise HTTPException(status_code=404, detail="No frame available.")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/intersections", summary="Status of every intersection that has reported")
async def intersections_status() -> dict[str, Any]:
    out = {}
    for iid in app_state.edge_seen:
        status = _edge_status(iid)
        status.pop("scene", None)          # vehicle positions are only needed by the live view (WebSocket)
        out[iid] = {**status, "alerts": len(_alerts(iid))}
    return out


@app.get("/metrics", response_model=MetricsResponse, summary="Get performance metrics")
async def get_metrics(intersection_id: Optional[str] = None) -> MetricsResponse:
    """
    Network-wide metrics over every online edge (or one junction with ``intersection_id``):
    mean wait across all approaches, summed throughput in vehicles per hour.
    """
    online = [iid for iid in app_state.edge_reports if app_state.edge_online(iid)
              and (intersection_id is None or iid == intersection_id)]
    if online:
        lanes_all: list[LaneMetricsInfo] = []
        throughput = 0
        lanes_first: dict[str, LaneMetricsInfo] = {}
        for iid in online:
            lanes_edge = _edge_lane_metrics(app_state.edge_reports[iid], iid)
            lanes_first = lanes_first or lanes_edge
            lanes_all += lanes_edge.values()
            t0, passed0 = app_state.edge_first[iid]
            passed = sum(m.throughput for m in lanes_edge.values())
            throughput += int((passed - passed0) / (max(time.time() - t0, 60.0) / 3600.0))
        return MetricsResponse(
            lanes=lanes_first if len(online) == 1 else {},
            global_avg_wait=round(sum(m.avg_wait_time for m in lanes_all) / max(len(lanes_all), 1), 1),
            global_throughput=throughput,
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


# ---------------------------------------------------------------------------
# History, analytics and exports (read from the traffic log)
# ---------------------------------------------------------------------------

def _bucket_for(minutes: int) -> float:
    """About 120 points per chart whatever the time range, never finer than one stored sample."""
    step = max(DB_SAMPLE_EVERY_S, 1.0)
    return max(step, round(minutes * 60 / 120 / step) * step)


def _analytics(iid: str, minutes: int) -> dict[str, Any]:
    since = time.time() - minutes * 60
    log = app_state.log
    return {
        "intersection_id": iid,
        "minutes": minutes,
        "since": since,
        "bucket_s": _bucket_for(minutes),
        "series": log.series(iid, since, _bucket_for(minutes)),
        "lanes": log.lane_summary(iid, since),
        "events": log.event_counts(iid, since),
        "decisions": log.decision_count(iid, since),
        "busiest_hour": log.busiest_hour(iid, since),
        "heatmap": log.heatmap(iid, since),
    }


@app.get("/events", summary="Event log")
async def events(intersection_id: str = Query(INTERSECTION_ID), minutes: int = Query(1440, ge=1, le=60 * 24 * 90),
                 limit: int = Query(100, ge=1, le=1000), kind: Optional[str] = None,
                 user: dict = Depends(require("viewer"))) -> list[dict[str, Any]]:
    return app_state.log.events(intersection_id, time.time() - minutes * 60, limit, kind)


@app.get("/analytics", summary="Stored history and per-approach summary")
async def analytics(intersection_id: str = Query(INTERSECTION_ID), minutes: int = Query(60, ge=5, le=60 * 24 * 90),
                    user: dict = Depends(require("viewer"))) -> dict[str, Any]:
    return _analytics(intersection_id, minutes)


def _csv(columns: list[str], rows: list[dict], name: str) -> Response:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow({**r, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["ts"]))})
    return Response(content=buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/export/samples.csv", summary="Download stored traffic samples")
async def export_samples(intersection_id: str = Query(INTERSECTION_ID), minutes: int = Query(1440, ge=1, le=60 * 24 * 90),
                         user: dict = Depends(require("viewer"))) -> Response:
    rows = app_state.log.samples(intersection_id, time.time() - minutes * 60)
    return _csv(SAMPLE_COLUMNS, rows, f"signal_iq_samples_{intersection_id}.csv")


@app.get("/export/events.csv", summary="Download the event log")
async def export_events(intersection_id: str = Query(INTERSECTION_ID), minutes: int = Query(1440, ge=1, le=60 * 24 * 90),
                        user: dict = Depends(require("viewer"))) -> Response:
    rows = app_state.log.events(intersection_id, time.time() - minutes * 60, limit=100_000)
    return _csv(EVENT_COLUMNS, rows, f"signal_iq_events_{intersection_id}.csv")


@app.get("/export/report.pdf", summary="Download a PDF traffic report")
async def export_report(intersection_id: str = Query(INTERSECTION_ID), minutes: int = Query(60, ge=5, le=60 * 24 * 90),
                        user: dict = Depends(require("viewer"))) -> Response:
    from signal_iq.api.report_pdf import build_report

    data = _analytics(intersection_id, minutes)
    recent = app_state.log.events(intersection_id, data["since"], limit=40)
    pdf = await asyncio.to_thread(build_report, data, recent, user["username"])
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="signal_iq_report_{intersection_id}.pdf"'})


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket) -> None:
    """
    WebSocket endpoint that streams signal state, lane metrics and alerts every second.

    **Protocol**: Client connects; server sends JSON :class:`LiveUpdateMessage`
    objects at ``API_WS_INTERVAL`` second intervals until the client disconnects.
    """
    await websocket.accept()
    app_state.ws_clients[websocket] = websocket.query_params.get("intersection_id") or INTERSECTION_ID
    logger.info("WebSocket client connected. Total: %d", len(app_state.ws_clients))
    try:
        while True:
            # Keep connection alive — client can send pings; we ignore data
            data = await websocket.receive_text()
            logger.debug("WS received: %s", data[:80])
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    finally:
        app_state.ws_clients.pop(websocket, None)


@app.get("/health", summary="Health check")
async def health() -> dict[str, Any]:
    """Return a simple health check response."""
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - app_state.start_time, 1),
        "version": app.version,
    }
