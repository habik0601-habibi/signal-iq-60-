"""
signal_iq/tools/benchmark.py
------------------------------
Performance measurements for the report (SRS PER-01, PER-02, PER-05).

  1. YOLO time per frame (yolov8n and yolov8m; detection and ByteTrack tracking)
  2. One edge perception cycle on four recorded feeds (what the edge does each second)
  3. RL decision time (observation building + PPO forward pass)
  4. Server API response time, in-process (FastAPI stack, no network)

Dashboard load time (PER-06) is measured in a browser, not here.

    python -m signal_iq.tools.benchmark            # writes results/benchmark_<stamp>.md / .json
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from signal_iq.config import RESULTS_DIR, RL_MODEL_PATH, YOLO_DEVICE
from signal_iq.detection.detector import resolve_device

PKG = Path(__file__).resolve().parents[1]
DEVICE = resolve_device(YOLO_DEVICE)
CLIPS = [PKG / "videos" / f"road_{d}.mp4" for d in ("north", "east", "south", "west")]


def stats(ms: list[float]) -> dict:
    ms = sorted(ms)
    return {"n": len(ms), "mean_ms": round(statistics.mean(ms), 1), "p50_ms": round(ms[len(ms) // 2], 1),
            "p95_ms": round(ms[min(len(ms) - 1, int(0.95 * len(ms)))], 1), "max_ms": round(ms[-1], 1)}


def frames(n: int) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(CLIPS[0]))
    out = []
    while len(out) < n:
        ok, f = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        out.append(f)
    cap.release()
    return out


def bench_yolo(weights: str, imgs: list[np.ndarray], track: bool) -> dict:
    from ultralytics import YOLO

    model = YOLO(weights)
    for f in imgs[:3]:                      # warm-up
        model.predict(f, verbose=False, device=DEVICE)
    times = []
    for f in imgs:
        t = time.perf_counter()
        if track:
            model.track(f, persist=True, tracker="bytetrack.yaml", verbose=False, device=DEVICE)
        else:
            model.predict(f, verbose=False, device=DEVICE)
        times.append((time.perf_counter() - t) * 1000)
    s = stats(times)
    s["fps"] = round(1000 / s["mean_ms"], 1)
    return s


def bench_edge_cycle(weights: str, cycles: int) -> dict:
    from signal_iq.edge.perception import VideoPerception

    p = VideoPerception([str(c) for c in CLIPS], weights, send_frames=True, tracking=True)
    p.observe()                             # warm-up
    times = []
    for _ in range(cycles):
        t = time.perf_counter()
        p.observe()
        times.append((time.perf_counter() - t) * 1000)
    p.close()
    return stats(times)


def bench_rl(decisions: int) -> dict:
    try:
        import libsumo  # noqa: F401  (load before anything pulls in sqlite3; see tests/conftest.py)
    except ImportError:
        pass
    from signal_iq.rl.rl_controller import RLPolicy
    from signal_iq.rl.traffic_env import TrafficSignalEnv

    policy = RLPolicy(RL_MODEL_PATH)
    env = TrafficSignalEnv(collect_metrics=False)
    env.reset(seed=1, options={"profile": "midday"})
    snaps = []
    for _ in range(min(decisions, 100)):
        snaps.append(env.last_snapshot)
        env.step(policy.select(env.last_snapshot))
    env.close()
    for s in snaps[:5]:
        policy.select(s)
    times = []
    for k in range(decisions):
        t = time.perf_counter()
        policy.select(snaps[k % len(snaps)])
        times.append((time.perf_counter() - t) * 1000)
    return stats(times)


def bench_api(calls: int) -> dict:
    from fastapi.testclient import TestClient

    from signal_iq.api import main as api

    tmp = Path(tempfile.mkdtemp())
    api.DB_PATH, api.USERS_PATH, api.SECRET_PATH = str(tmp / "b.db"), str(tmp / "u.json"), str(tmp / "s.key")
    api.SETTINGS_PATH, api.AUTH_ENABLED = str(tmp / "set.json"), False
    api.app_state.__init__()
    tc = TestClient(api.app)
    lanes = {f"lane_{i}": {"count": 6.0, "queue": 3.0, "avg_wait": 12.0, "passed": 40} for i in range(4)}
    report = {"intersection_id": "int-001", "ts": time.time(), "mode": "simulation", "perception": "bench",
              "output": "simulated", "policy": "rl_ppo", "control": "ai", "phase": "GREEN", "green_lane": "lane_0",
              "signal_state": {f"lane_{i}": {"signal": "GREEN" if i == 0 else "RED", "remaining": 10.0} for i in range(4)},
              "lanes": lanes, "decision": None, "decisions": 0, "hour": 8.0, "frames": {}, "events": []}
    out = {}
    for name, call in (("POST /edge/report", lambda: tc.post("/edge/report", json={**report, "ts": time.time()})),
                       ("GET /intersections", lambda: tc.get("/intersections")),
                       ("GET /analytics (1 h)", lambda: tc.get("/analytics", params={"minutes": 60})),
                       ("GET /export/samples.csv", lambda: tc.get("/export/samples.csv", params={"minutes": 60}))):
        times = []
        for _ in range(calls):
            t = time.perf_counter()
            assert call().status_code == 200
            times.append((time.perf_counter() - t) * 1000)
        out[name] = stats(times)
    api.app_state.log.close()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--cycles", type=int, default=20)
    ap.add_argument("--decisions", type=int, default=500)
    ap.add_argument("--calls", type=int, default=300)
    args = ap.parse_args()

    import torch

    res: dict = {"machine": {"cpu": platform.processor(), "python": platform.python_version(),
                             "torch": torch.__version__, "cuda": torch.cuda.is_available(), "device": DEVICE}}
    res["rl_decision"] = bench_rl(args.decisions)          # first: libsumo must load before sqlite3
    print("RL", res["rl_decision"], flush=True)
    imgs = frames(args.frames)
    h, w = imgs[0].shape[:2]
    res["frame_size"] = f"{w}x{h}"
    res["yolo"] = {}
    for weights in ("yolov8n.pt", "models/yolov8n_bmd45.pt", "yolov8m.pt"):
        path = str(PKG / weights)
        res["yolo"][f"{weights} detect"] = bench_yolo(path, imgs, track=False)
        res["yolo"][f"{weights} track"] = bench_yolo(path, imgs, track=True)
        print(weights, res["yolo"][f"{weights} detect"], res["yolo"][f"{weights} track"], flush=True)
    res["edge_cycle_yolov8n"] = bench_edge_cycle(str(PKG / "models" / "yolov8n_bmd45.pt"), args.cycles)
    print("edge", res["edge_cycle_yolov8n"], flush=True)
    res["api"] = bench_api(args.calls)
    print("api", res["api"], flush=True)

    y = res["yolo"]
    lines = [
        f"# Performance measurements ({time.strftime('%Y-%m-%d %H:%M')})",
        "",
        f"Machine: {res['machine']['cpu']}, PyTorch {res['machine']['torch']}, "
        f"CUDA {'available' if res['machine']['cuda'] else 'not available (CPU only)'}. Frames {res['frame_size']}.",
        "",
        "## YOLO per frame (PER-01)",
        "",
        "| Model | Mode | Mean ms | p95 ms | FPS |",
        "|---|---|---|---|---|",
        *[f"| {k.split()[0].replace('models/', '').replace('.pt', '')} | {k.split()[1]} | {v['mean_ms']} | {v['p95_ms']} | {v['fps']} |" for k, v in y.items()],
        "",
        "SRS PER-01 asks for 10 FPS on an RTX 3060 GPU.",
        "",
        "## Edge perception cycle (four feeds, two frames each, ByteTrack, yolov8n fine-tuned on BMD-45)",
        "",
        f"Mean {res['edge_cycle_yolov8n']['mean_ms']} ms, p95 {res['edge_cycle_yolov8n']['p95_ms']} ms "
        "per cycle. The edge runs one cycle per second, so this is the share of each second spent on vision.",
        "",
        "## RL decision (PER-02: <= 200 ms)",
        "",
        f"Mean {res['rl_decision']['mean_ms']} ms, p95 {res['rl_decision']['p95_ms']} ms over "
        f"{res['rl_decision']['n']} decisions (observation + PPO forward pass).",
        "",
        "## Server API, in-process (PER-05: p95 < 500 ms)",
        "",
        "| Endpoint | Mean ms | p95 ms | Max ms |",
        "|---|---|---|---|",
        *[f"| {k} | {v['mean_ms']} | {v['p95_ms']} | {v['max_ms']} |" for k, v in res["api"].items()],
        "",
        "In-process calls (FastAPI TestClient) exclude network time; on one machine or a LAN that adds about 1 ms.",
    ]
    out = Path(RESULTS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    (out / f"benchmark_{stamp}.md").write_text("\n".join(lines) + "\n")
    (out / f"benchmark_{stamp}.json").write_text(json.dumps(res, indent=2))
    (out / "benchmark_latest.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
