"""
signal_iq/edge/perception.py
------------------------------
Where the edge computer's per-approach counts and queues come from.

``VideoPerception``  YOLO on four camera feeds / recorded clips (N, E, S, W).
                     Queue = vehicles that did not move between two frames
                     ~0.3 s apart, so it measures stopped traffic, not just
                     vehicles near the bottom of the frame.  With tracking on
                     (default), ByteTrack gives each vehicle an ID, so the
                     still-test matches the same vehicle, each stopped vehicle's
                     wait is timed, and vehicles leaving the view are counted.
                     The footage cannot react to our lights, so this runs in
                     *shadow mode*.
``SumoPerception``   SUMO plays the world.  The lights we choose are applied
                     to SUMO, so traffic really responds - this is the
                     closed-loop proof that the agent reduces waiting time.
                     ``gui=True`` opens sumo-gui for the audience.
"""

from __future__ import annotations

import base64
import logging
import math
import time
from abc import ABC, abstractmethod
from typing import Optional

import cv2
import numpy as np

from signal_iq.config import (
    CAMERA_RECONNECT_S,
    EMERGENCY_CLASSES,
    EMERGENCY_CONFIDENCE_THRESHOLD,
    RL_NUM_LANES,
)

logger = logging.getLogger(__name__)


class Perception(ABC):
    mode: str = "shadow"          # shown on the dashboard
    source: str = ""

    @abstractmethod
    def observe(self) -> tuple[list[float], list[float]]:
        """Return (counts, queues) per approach."""

    def advance(self, lights: tuple[str, ...]) -> None:
        """One second has passed with these lights showing."""

    def lane_metrics(self) -> Optional[list[dict]]:
        """Measured wait / throughput per approach where available (SUMO ground truth, or video tracking)."""
        return None

    def frames(self) -> dict[str, str]:
        """Latest annotated JPEG per approach, base64, for the dashboard."""
        return {}

    def emergencies(self) -> list[float]:
        """Highest emergency-vehicle confidence seen on each approach in the last observation (0 = none)."""
        return [0.0] * RL_NUM_LANES

    def camera_status(self) -> Optional[list[bool]]:
        """Whether each approach's camera is delivering frames (None when there are no cameras)."""
        return None

    def scene(self) -> Optional[dict]:
        """Vehicle positions for the dashboard's bird's-eye view (simulation only)."""
        return None

    def set_lane_regions(self, regions: dict) -> None:
        """Per-lane polygons for each camera (cameras only): ``{"lane_0": [[[x, y], ...], ...], ...}``."""

    def lane_breakdown(self) -> Optional[list[list[dict]]]:
        """Per-lane counts inside each approach, when lane regions are set (cameras only)."""
        return None

    def spawn_emergency(self, approach: int) -> bool:
        """Send an emergency vehicle in on *approach* (simulation only); False when not possible."""
        return False

    def close(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Video / camera
# ---------------------------------------------------------------------------


class FrameSource:
    """
    A camera index, RTSP/HTTP URL, or video file (looped, played in real time).

    A live camera that stops delivering frames is marked disconnected and
    reopened every ``CAMERA_RECONNECT_S`` seconds; the edge keeps running on the
    last good measurement meanwhile.  A live camera that is down at start-up is
    retried the same way instead of stopping the edge.  A file that cannot be
    opened is a configuration error and raises.
    """

    LOST_AFTER_FAILS = 3

    def __init__(self, src: str, opener=cv2.VideoCapture) -> None:
        self.src = src
        self.live = src.isdigit() or "://" in src
        self._opener = opener
        self.connected = False
        self._fails = 0
        self._last_try = time.monotonic()
        self.cap = self._open()
        if not self.connected and not self.live:
            raise RuntimeError(f"Cannot open video source '{src}'")
        if not self.connected:
            logger.warning("Camera '%s' unavailable at start - retrying every %.0f s.", src, CAMERA_RECONNECT_S)
        self.fps = (self.cap.get(cv2.CAP_PROP_FPS) if self.connected else 0) or 25.0
        self.total = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) if self.connected else 0
        self.t0 = time.monotonic()
        self.pos = -1

    def _open(self):
        cap = self._opener(int(self.src) if self.src.isdigit() else self.src)
        self.connected = bool(cap.isOpened())
        if self.connected and self.live:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _read_live(self) -> Optional[np.ndarray]:
        if not self.connected:
            if time.monotonic() - self._last_try < CAMERA_RECONNECT_S:
                return None
            self._last_try = time.monotonic()
            self.cap.release()
            self.cap = self._open()
            if not self.connected:
                return None
            logger.info("Camera '%s' reconnected.", self.src)
            self._fails = 0
        for _ in range(4):        # drop buffered frames so we always see "now"
            self.cap.grab()
        ok, frame = self.cap.retrieve()
        if ok:
            self._fails = 0
            return frame
        self._fails += 1
        if self._fails >= self.LOST_AFTER_FAILS:
            logger.warning("Camera '%s' lost - reconnecting.", self.src)
            self.connected = False
            self._last_try = time.monotonic()
        return None

    def read(self) -> Optional[np.ndarray]:
        if self.live:
            return self._read_live()
        target = int((time.monotonic() - self.t0) * self.fps) % max(self.total, 1)
        if target < self.pos or target - self.pos > 60:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            self.pos = target - 1
        while self.pos < target - 1:
            self.cap.grab()
            self.pos += 1
        return self._read_looping()

    def read_after(self, gap_s: float) -> Optional[np.ndarray]:
        """A second frame roughly *gap_s* later than the last read (exact for files)."""
        if self.live:
            return self.read()
        for _ in range(max(1, int(self.fps * gap_s)) - 1):
            self.cap.grab()
            self.pos += 1
        return self._read_looping()

    def _read_looping(self) -> Optional[np.ndarray]:
        """Read the next file frame, wrapping to the start when the clip ends."""
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.pos = -1
            ok, frame = self.cap.read()
        self.pos += 1
        return frame if ok else None

    def close(self) -> None:
        self.cap.release()


def count_stopped(first: list[list[int]], second: list[list[int]], still_fraction: float = 0.25) -> int:
    """
    Vehicles in *second* that match a box in *first* (one-to-one, nearest centre)
    and moved less than *still_fraction* of their own box height in between.
    The frames are ~0.3 s apart, so a moving car shifts most of a car length while
    a queued one stays put; scaling by box size keeps the test fair near and far.
    """
    unmatched = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in first]
    stopped = 0
    for b in second:
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        limit = still_fraction * max(b[3] - b[1], 1)
        best, best_d = None, limit
        for k, (px, py) in enumerate(unmatched):
            d = math.hypot(cx - px, cy - py)
            if d <= best_d:
                best, best_d = k, d
        if best is not None:
            unmatched.pop(best)
            stopped += 1
    return stopped


def split_stopped(first: list[dict], second: list[dict], still_fraction: float = 0.25) -> tuple[int, set[int]]:
    """
    Stopped vehicles between two frames when detections may carry a tracker ``id``.
    Tracked vehicles are compared with themselves (same ID); untracked ones fall back
    to :func:`count_stopped`.  Returns (stopped count, IDs of stopped tracked vehicles).
    """
    prev = {d["id"]: d["bbox"] for d in first if d.get("id") is not None}
    still: set[int] = set()
    for d in second:
        tid, b = d.get("id"), d["bbox"]
        if tid is None or tid not in prev:
            continue
        p = prev[tid]
        shift = math.hypot((b[0] + b[2] - p[0] - p[2]) / 2, (b[1] + b[3] - p[1] - p[3]) / 2)
        if shift < still_fraction * max(b[3] - b[1], 1):
            still.add(tid)
    loose = count_stopped([d["bbox"] for d in first if d.get("id") is None],
                          [d["bbox"] for d in second if d.get("id") is None], still_fraction)
    return len(still) + loose, still


class VehicleTracks:
    """
    Per-approach bookkeeping on tracked vehicles: how long each has been stopped, and how many left.

    The edge samples each camera about once a second, so a fast vehicle can get a fresh ID on
    the next sample.  Such fragments are not counted as departures: a track must have been
    seen ``MIN_HITS`` times before it counts as a vehicle that passed.
    """

    FORGET_S = 5.0
    MIN_HITS = 3

    def __init__(self) -> None:
        self.stopped_since: dict[int, float] = {}
        self.last_seen: dict[int, float] = {}
        self.hits: dict[int, int] = {}
        self.passed = 0

    def update(self, now: float, visible: set[int], stopped: set[int]) -> None:
        for tid in visible:
            self.last_seen[tid] = now
            self.hits[tid] = self.hits.get(tid, 0) + 1
        for tid in list(self.stopped_since):
            if tid not in stopped:
                del self.stopped_since[tid]          # moving again (or out of view)
        for tid in stopped:
            self.stopped_since.setdefault(tid, now)
        for tid, seen in list(self.last_seen.items()):
            if now - seen > self.FORGET_S:           # gone for good: it left the camera's view
                del self.last_seen[tid]
                self.stopped_since.pop(tid, None)
                if self.hits.pop(tid, 0) >= self.MIN_HITS:
                    self.passed += 1

    def avg_wait(self, now: float) -> float:
        waits = [now - t for t in self.stopped_since.values()]
        return sum(waits) / len(waits) if waits else 0.0


class VideoPerception(Perception):
    mode = "shadow"
    PAIR_GAP_S = 0.3
    tracking = False                         # set per instance in __init__
    _metrics: Optional[list[dict]] = None
    lane_regions: list = []                  # per camera; set per instance in __init__ / set_lane_regions
    _breakdown: Optional[list[list[dict]]] = None

    def __init__(self, sources: list[str], model_path: str, send_frames: bool = True, tracking: bool = True) -> None:
        from signal_iq.detection.detector import VehicleDetector

        if len(sources) != RL_NUM_LANES:
            raise ValueError(f"Need {RL_NUM_LANES} sources (N, E, S, W), got {len(sources)}")
        self.source = "camera" if any(s.isdigit() or "://" in s for s in sources) else "recorded video"
        self.feeds = [FrameSource(s) for s in sources]
        self.detector = VehicleDetector(model_path=model_path)
        self.tracking = tracking
        self._trackers: list = []
        self._tracks = [VehicleTracks() for _ in sources]
        if tracking:
            from ultralytics import YOLO
            # One model per camera: ByteTrack keeps its state inside the model.
            self._trackers = [YOLO(model_path) for _ in sources]
            self.source += " + ByteTrack"
        self.send_frames = send_frames
        self._frames: dict[str, str] = {}
        self._last = ([0.0] * RL_NUM_LANES, [0.0] * RL_NUM_LANES)
        self._metrics: Optional[list[dict]] = None
        self.lane_regions: list[list[list[list[float]]]] = [[] for _ in sources]   # normalised polygons per camera
        self._breakdown: Optional[list[list[dict]]] = None

    def _detect(self, frame: Optional[np.ndarray], i: int = 0) -> list[dict]:
        if frame is None:
            return []
        if not self.tracking:
            return self.detector.detect(frame)
        det = self.detector
        model = self._trackers[i]
        result = model.track(frame, persist=True, conf=det.confidence, iou=det.iou, device=det.device,
                             tracker="bytetrack.yaml", verbose=False)[0]
        out: list[dict] = []
        if result.boxes is None:
            return out
        ids = result.boxes.id.tolist() if result.boxes.id is not None else [None] * len(result.boxes)
        for box, tid in zip(result.boxes, ids):
            name = model.names[int(box.cls[0].item())].lower()
            if not det._is_vehicle(name):
                continue
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            out.append({"bbox": [int(x1), int(y1), int(x2), int(y2)], "confidence": round(float(box.conf[0].item()), 4),
                        "class_name": name, "id": None if tid is None else int(tid)})
        return out

    def set_lane_regions(self, regions: dict) -> None:
        self.lane_regions = [list(regions.get(f"lane_{i}") or []) for i in range(len(self.feeds))]
        if not any(self.lane_regions):
            self._breakdown = None

    def observe(self) -> tuple[list[float], list[float]]:
        first = [self._detect(feed.read(), i) for i, feed in enumerate(self.feeds)]
        counts, queues, emergency = [], [], [0.0] * RL_NUM_LANES
        breakdown: list[list[dict]] = []
        now = time.monotonic()
        for i, feed in enumerate(self.feeds):
            frame = feed.read_after(self.PAIR_GAP_S)
            if frame is None:
                # A missing frame must not look like an empty road: keep the last good measurement.
                counts.append(self._last[0][i])
                queues.append(self._last[1][i])
                continue
            dets = self._detect(frame, i)
            polys = self.lane_regions[i] if i < len(self.lane_regions) else []
            if polys:
                # Lane regions: keep vehicles whose ground point lies in a lane; anything else (parked cars,
                # the opposite carriageway, a side road) is outside the approach and not counted.
                h, w = frame.shape[:2]                 # both frames of the pair come from the same camera
                lane_of = [assign_lane(d["bbox"], polys, w, h) for d in dets]
                first_lane = [assign_lane(d["bbox"], polys, w, h) for d in first[i]]
                kept = [d for d, k in zip(dets, lane_of) if k is not None]
                stopped, still_ids = split_stopped([d for d, k in zip(first[i], first_lane) if k is not None], kept)
                lanes = []
                for k in range(len(polys)):
                    mine = [d for d, ln in zip(dets, lane_of) if ln == k]
                    before = [d for d, ln in zip(first[i], first_lane) if ln == k]
                    lanes.append({"count": len(mine), "stopped": split_stopped(before, mine)[0]})
                breakdown.append(lanes)
                dets = kept
            else:
                stopped, still_ids = split_stopped(first[i], dets)
                breakdown.append([])
            boxes = [d["bbox"] for d in dets]
            counts.append(float(len(boxes)))
            queues.append(float(stopped))
            if self.tracking:
                self._tracks[i].update(now, {d["id"] for d in dets if d.get("id") is not None}, still_ids)
            emergency[i] = max((d["confidence"] for d in dets
                                if d.get("class_name", "").lower() in EMERGENCY_CLASSES
                                and d["confidence"] >= EMERGENCY_CONFIDENCE_THRESHOLD), default=0.0)
            if self.send_frames:
                self._frames[f"lane_{i}"] = _annotate(frame, boxes, len(boxes), int(queues[-1]), polys, breakdown[-1])
        self._last = (list(counts), list(queues))
        self._breakdown = breakdown if any(breakdown) else None
        self._emergency = emergency
        if self.tracking:
            self._metrics = [{"avg_wait": t.avg_wait(now), "passed": t.passed} for t in self._tracks]
        return counts, queues

    def lane_metrics(self) -> Optional[list[dict]]:
        return self._metrics

    def lane_breakdown(self) -> Optional[list[list[dict]]]:
        return self._breakdown

    def frames(self) -> dict[str, str]:
        return self._frames

    def emergencies(self) -> list[float]:
        return list(getattr(self, "_emergency", [0.0] * RL_NUM_LANES))

    def camera_status(self) -> Optional[list[bool]]:
        return [f.connected for f in self.feeds]

    def close(self) -> None:
        for f in self.feeds:
            f.close()


LANE_COLOURS = [(255, 191, 56), (94, 197, 34), (11, 158, 245), (153, 102, 255)]   # BGR: blue, green, amber, violet


def assign_lane(bbox: list[int], polys: list[list[list[float]]], width: int, height: int) -> Optional[int]:
    """Index of the lane polygon that contains the box's ground point (bottom centre), or None."""
    gx, gy = (bbox[0] + bbox[2]) / 2.0, float(bbox[3]) - 1.0
    for k, poly in enumerate(polys):
        pts = np.array([[p[0] * width, p[1] * height] for p in poly], dtype=np.float32)
        if len(pts) >= 3 and cv2.pointPolygonTest(pts, (gx, gy), False) >= 0:
            return k
    return None


def _annotate(frame: np.ndarray, boxes: list[list[int]], count: int, stopped: int,
              polys: Optional[list] = None, lanes: Optional[list[dict]] = None) -> str:
    img = frame.copy()
    if polys:
        h, w = img.shape[:2]
        overlay = img.copy()
        for k, poly in enumerate(polys):
            pts = np.array([[p[0] * w, p[1] * h] for p in poly], dtype=np.int32)
            cv2.fillPoly(overlay, [pts], LANE_COLOURS[k % len(LANE_COLOURS)])
        img = cv2.addWeighted(overlay, 0.22, img, 0.78, 0)
        for k, poly in enumerate(polys):
            pts = np.array([[p[0] * w, p[1] * h] for p in poly], dtype=np.int32)
            colour = LANE_COLOURS[k % len(LANE_COLOURS)]
            cv2.polylines(img, [pts], True, colour, 3, cv2.LINE_AA)
            label = f"lane {k + 1}: {lanes[k]['count']}" if lanes and k < len(lanes) else f"lane {k + 1}"
            x, y = int(pts[:, 0].mean()), int(pts[:, 1].max()) - 12
            cv2.putText(img, label, (x - 50, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5, cv2.LINE_AA)
            cv2.putText(img, label, (x - 50, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, colour, 2, cv2.LINE_AA)
    for x1, y1, x2, y2 in boxes:
        cv2.rectangle(img, (x1, y1), (x2, y2), (60, 220, 60), 2)
    cv2.putText(img, f"vehicles {count}  stopped {stopped}", (12, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
    h, w = img.shape[:2]
    scale = 480 / max(w, 1)
    img = cv2.resize(img, (480, int(h * scale)))
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
    return base64.b64encode(buf.tobytes()).decode() if ok else ""


# ---------------------------------------------------------------------------
# SUMO closed loop
# ---------------------------------------------------------------------------


class SumoPerception(Perception):
    mode = "simulation"
    source = "SUMO"

    def __init__(self, profile_name: str, executor, gui: bool = False, seed: int = 0,
                 emergency_every: int = 0, profiles_path: Optional[str] = None) -> None:
        from signal_iq.rl.demand import load_profiles
        from signal_iq.sumo.sumo_sim import SumoSim

        profiles = load_profiles(profiles_path) if profiles_path else load_profiles()
        if profile_name not in profiles:
            raise ValueError(f"Unknown profile '{profile_name}'. Options: {', '.join(profiles)}")
        self.profile = profiles[profile_name]
        self.source = f"SUMO ({profile_name})"
        self.sim = SumoSim(self.profile, np.random.default_rng(seed), duration=6 * 3600,
                           gui=gui, collect_metrics=False, emergency_every=emergency_every,
                           allow_emergency=True)
        self.sim.start()
        self.sim.warmup(executor)
        self._metrics: Optional[list[dict]] = None

    def observe(self) -> tuple[list[float], list[float]]:
        return self.sim.counts(), self.sim.queues()

    def advance(self, lights: tuple[str, ...]) -> None:
        self.sim.step(lights)
        self._metrics = self.sim.approach_metrics()

    def lane_metrics(self) -> Optional[list[dict]]:
        return self._metrics

    def emergencies(self) -> list[float]:
        # SUMO knows each vehicle's type, standing in for a detector trained on emergency vehicles.
        return [1.0 if seen else 0.0 for seen in self.sim.emergency_in_zone()]

    def scene(self) -> Optional[dict]:
        from signal_iq.config import DETECTION_ZONE_M
        from signal_iq.sumo.sumo_sim import SCENE_RADIUS_M

        return {"vehicles": self.sim.vehicles(), "radius_m": SCENE_RADIUS_M, "zone_m": DETECTION_ZONE_M,
                "lefthand": True, "lanes_per_approach": 2}

    def spawn_emergency(self, approach: int) -> bool:
        self.sim.add_emergency_vehicle(approach)
        return True

    def close(self) -> None:
        self.sim.close()
