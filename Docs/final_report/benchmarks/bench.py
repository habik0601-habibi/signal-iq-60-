"""
Re-runnable benchmark harness for Signal-IQ (final report).

Run from the project root (D:\\Signal-IQ FYP_Antigravity) with the project venv:

    set PYTHONPATH=.
    signal_iq\\venv\\Scripts\\python.exe Docs\\final_report\\benchmarks\\bench.py --sections all --out Docs\\final_report\\benchmarks\\results.json

Sections: machine yolo rl executor env edge api pytest loc   (or "all")
Prints one JSON document to stdout (and writes it to --out).  Read-only with respect to
signal_iq/: it imports project code, starts a throw-away uvicorn server for the API
section, and never trains or modifies anything.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]          # project root
PKG = ROOT / "signal_iq"
BENCH_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
PY = sys.executable

VIDEOS = [str(PKG / "videos" / f"road_{d}.mp4") for d in ("north", "east", "south", "west")]


def stats_ms(samples_s: list[float]) -> dict:
    a = np.asarray(samples_s, dtype=float) * 1000.0
    return {
        "n": int(a.size),
        "median_ms": round(float(np.median(a)), 3),
        "p95_ms": round(float(np.percentile(a, 95)), 3),
        "mean_ms": round(float(a.mean()), 3),
        "min_ms": round(float(a.min()), 3),
        "max_ms": round(float(a.max()), 3),
    }


def log(msg: str) -> None:
    print(f"[bench] {msg}", file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- machine
def ps(cmd: str) -> str:
    try:
        return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                              text=True, timeout=60).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"unavailable ({exc})"


def section_machine() -> dict:
    import torch
    import ultralytics
    out = {
        "cpu": ps("(Get-CimInstance Win32_Processor | Select -First 1).Name"),
        "cpu_cores": ps("(Get-CimInstance Win32_Processor | Select -First 1).NumberOfCores"),
        "cpu_threads": ps("(Get-CimInstance Win32_Processor | Select -First 1).NumberOfLogicalProcessors"),
        "ram_gb": round(int(ps("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")) / 2**30, 1),
        "gpu": ps("(Get-CimInstance Win32_VideoController | Select -First 1).Name"),
        "os": ps("(Get-CimInstance Win32_OperatingSystem | % { $_.Caption + ' ' + $_.Version })"),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "torch_cuda_available": bool(torch.cuda.is_available()),
        "torch_cuda_build": torch.version.cuda,
        "ultralytics": ultralytics.__version__,
        "numpy": np.__version__,
        "torch_threads": torch.get_num_threads(),
    }
    try:
        import stable_baselines3
        out["stable_baselines3"] = stable_baselines3.__version__
    except Exception:  # noqa: BLE001
        pass
    return out


# --------------------------------------------------------------------------- yolo
def sample_frames(path: str, total: int):
    import cv2
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idx = np.linspace(0, n - 1, total).astype(int)
    frames = []
    for i in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if ok:
            frames.append(f)
    cap.release()
    return frames, n, (frames[0].shape[1], frames[0].shape[0])


def section_yolo(warmup: int = 5, measured: int = 100) -> dict:
    from ultralytics import YOLO
    from signal_iq.detection.detector import VehicleDetector

    frames, n_video_frames, size = sample_frames(VIDEOS[0], warmup + measured)
    res = {"clip": "signal_iq/videos/road_north.mp4", "clip_frames": n_video_frames, "frame_size": size,
           "frames_sampled": len(frames), "warmup_discarded": warmup, "measured": len(frames) - warmup,
           "imgsz": 640, "device": "cpu", "models": {}}
    for name in ("yolov8n", "yolov8m"):
        weights = str(PKG / f"{name}.pt")
        log(f"YOLO raw predict {name}")
        model = YOLO(weights)
        wall, pre, inf, post = [], [], [], []
        for k, fr in enumerate(frames):
            t0 = time.perf_counter()
            r = model.predict(source=fr, imgsz=640, device="cpu", verbose=False, conf=0.40, iou=0.45)
            dt = time.perf_counter() - t0
            if k >= warmup:
                wall.append(dt)
                sp = r[0].speed
                pre.append(sp["preprocess"] / 1000)
                inf.append(sp["inference"] / 1000)
                post.append(sp["postprocess"] / 1000)
        del model
        log(f"YOLO wrapper VehicleDetector.detect {name}")
        det = VehicleDetector(model_path=weights)
        wrap, n_det = [], []
        for k, fr in enumerate(frames):
            t0 = time.perf_counter()
            d = det.detect(fr)
            dt = time.perf_counter() - t0
            if k >= warmup:
                wrap.append(dt)
                n_det.append(len(d))
        res["models"][name] = {
            "raw_predict_wall": stats_ms(wall),
            "raw_predict_fps_from_median": round(1000.0 / (np.median(wall) * 1000), 2),
            "ultralytics_preprocess": stats_ms(pre),
            "ultralytics_inference": stats_ms(inf),
            "ultralytics_postprocess": stats_ms(post),
            "VehicleDetector.detect": stats_ms(wrap),
            "VehicleDetector.detect_fps_from_median": round(1000.0 / (np.median(wrap) * 1000), 2),
            "mean_vehicles_detected_per_frame": round(float(np.mean(n_det)), 2),
        }
    return res


# --------------------------------------------------------------------------- rl
def random_snapshots(n: int, seed: int = 0):
    from signal_iq.rl.observation import Snapshot
    rng = np.random.default_rng(seed)
    snaps = []
    for _ in range(n):
        counts = rng.integers(0, 26, 4).astype(float)
        queues = np.minimum(rng.integers(0, 26, 4), counts).astype(float)
        snaps.append(Snapshot(
            counts=counts.tolist(), queues=queues.tolist(),
            green_approach=int(rng.integers(0, 4)), in_clearance=bool(rng.integers(0, 2)),
            green_elapsed=float(rng.uniform(0, 60)),
            since_green=rng.uniform(0, 120, 4).tolist(), hour=float(rng.uniform(0, 24))))
    return snaps


def section_rl(n: int = 2000, warmup: int = 20) -> dict:
    from signal_iq.rl.observation import build_observation
    from signal_iq.rl.rl_controller import RLPolicy
    model_path = str(PKG / "models" / "rl_model.zip")
    t0 = time.perf_counter()
    pol = RLPolicy(model_path)
    load_s = time.perf_counter() - t0
    assert pol.using_rl, "RL model failed to load"
    snaps = random_snapshots(n + warmup)
    times, actions = [], []
    for k, s in enumerate(snaps):
        t0 = time.perf_counter()
        a = pol.select(s)
        dt = time.perf_counter() - t0
        if k >= warmup:
            times.append(dt)
            actions.append(a)
    obs_t = []
    for s in snaps[warmup:]:
        t0 = time.perf_counter()
        build_observation(s)
        obs_t.append(time.perf_counter() - t0)
    return {"model": "signal_iq/models/rl_model.zip", "snapshots": n, "warmup_discarded": warmup,
            "model_load_s": round(load_s, 3), "RLPolicy.select": stats_ms(times),
            "build_observation_only": stats_ms(obs_t),
            "action_histogram": {str(a): int(actions.count(a)) for a in range(4)}}


# --------------------------------------------------------------------------- executor
def section_executor(n: int = 100_000) -> dict:
    from signal_iq.controller.phase_executor import PhaseExecutor
    rng = np.random.default_rng(1)
    ex = PhaseExecutor()
    reqs = rng.integers(0, 4, n)
    queues = rng.integers(0, 12, (n, 4)).astype(float).tolist()
    # request a random approach every 5th tick (same cadence as the edge decision interval)
    tick_times = []
    pc = time.perf_counter_ns
    wall0 = time.perf_counter()
    for i in range(n):
        if i % 5 == 0:
            ex.request(int(reqs[i]))
        t0 = pc()
        ex.tick(1.0, queues[i])
        tick_times.append(pc() - t0)
    wall = time.perf_counter() - wall0
    a = np.asarray(tick_times) / 1e3   # microseconds
    return {"ticks": n, "total_loop_wall_s": round(wall, 4),
            "tick_median_us": round(float(np.median(a)), 3), "tick_p95_us": round(float(np.percentile(a, 95)), 3),
            "tick_mean_us": round(float(a.mean()), 3), "tick_max_us": round(float(a.max()), 3),
            "note": "per-call times include ~0.1-0.2 us of perf_counter_ns overhead; request() every 5th tick is outside the timed region"}


# --------------------------------------------------------------------------- env
def section_env() -> dict:
    from signal_iq.rl.baselines import ActuatedPolicy
    from signal_iq.rl.traffic_env import TrafficSignalEnv
    out = {}
    for profile in ("morning_rush", "night"):
        log(f"SUMO env episode {profile}")
        env = TrafficSignalEnv(collect_metrics=False)
        t0 = time.perf_counter()
        env.reset(seed=0, options={"profile": profile})
        reset_s = time.perf_counter() - t0
        pol = ActuatedPolicy()
        pol.reset()
        step_t, steps = [], 0
        truncated = False
        while not truncated:
            a = pol.select(env.last_snapshot)
            t0 = time.perf_counter()
            _, _, _, truncated, _ = env.step(a)
            step_t.append(time.perf_counter() - t0)
            steps += 1
        env.close()
        tot = float(sum(step_t))
        out[profile] = {
            "episode_sim_seconds": 1200, "decision_interval_s": 5, "env_steps": steps,
            "reset_incl_90s_warmup_s": round(reset_s, 3),
            "env_step_total_s": round(tot, 3),
            "env_steps_per_s": round(steps / tot, 2),
            "sim_seconds_per_wall_second": round(1200 / tot, 1),
            "env_step_latency": stats_ms(step_t),
        }
    out["note"] = "libsumo in-process, no GUI, collect_metrics=False, ActuatedPolicy picks actions (cost excluded from step timing)"
    return out


# --------------------------------------------------------------------------- edge
def _time_edge(perception, executor, n_ticks: int, warm: int) -> dict:
    from signal_iq.edge.edge_runner import Clock, EdgeController
    from signal_iq.outputs.signal_output import SimulatedOutput
    from signal_iq.rl.rl_controller import RLPolicy

    obs_t = []
    real_observe = perception.observe

    def timed_observe():
        t0 = time.perf_counter()
        r = real_observe()
        obs_t.append(time.perf_counter() - t0)
        return r
    perception.observe = timed_observe
    edge = EdgeController(perception, RLPolicy(str(PKG / "models" / "rl_model.zip")), SimulatedOutput(),
                          executor, None, Clock(8.0), "int-bench")
    tick = []
    last = None
    for k in range(warm + n_ticks):
        t0 = time.perf_counter()
        last = edge.step(None)
        dt = time.perf_counter() - t0
        if k >= warm:
            tick.append(dt)
    obs = obs_t[warm:]
    return {"ticks_measured": n_ticks, "warmup_ticks_discarded": warm,
            "EdgeController.step": stats_ms(tick),
            "of_which_perception.observe": stats_ms(obs),
            "step_seconds_median": round(float(np.median(tick)), 4),
            "step_seconds_mean": round(float(np.mean(tick)), 4),
            "fits_1s_budget_median": bool(np.median(tick) < 1.0),
            "ticks_over_1s": int(sum(1 for x in tick if x > 1.0)),
            "report_has_frames": bool(last and last.get("frames")),
            "report_json_bytes": len(json.dumps(last))}, last


def section_edge(n_ticks: int = 30, warm: int = 2) -> dict:
    from signal_iq.controller.phase_executor import PhaseExecutor
    from signal_iq.edge.perception import SumoPerception, VideoPerception
    out = {}
    log("edge video (yolov8n)")
    ex = PhaseExecutor()
    vp = VideoPerception(VIDEOS, str(PKG / "yolov8n.pt"))
    out["video_yolov8n"], rep = _time_edge(vp, ex, n_ticks, warm)
    vp.close()
    out["video_yolov8n"]["detector"] = "yolov8n.pt (4 feeds x 2 detections per tick = 8 inferences/tick, 1920x1080 input)"
    # save the realistic report for the API section
    try:
        (BENCH_DIR / "_sample_report.json").write_text(json.dumps(rep))
    except Exception:  # noqa: BLE001
        pass
    log("edge sumo night")
    ex = PhaseExecutor()
    sp = SumoPerception("night", ex)
    out["sumo_night"], _ = _time_edge(sp, ex, n_ticks, warm)
    sp.close()
    return out


# --------------------------------------------------------------------------- api
def section_api(n: int = 200, warm: int = 10, port: int = 8000) -> dict:
    import requests
    base = f"http://127.0.0.1:{port}"
    try:
        requests.get(base + "/health", timeout=1)
        raise RuntimeError(f"port {port} already in use; stop that server first")
    except requests.ConnectionError:
        pass
    sample = BENCH_DIR / "_sample_report.json"
    if not sample.exists():
        from signal_iq.controller.phase_executor import PhaseExecutor
        from signal_iq.edge.perception import VideoPerception
        ex = PhaseExecutor()
        vp = VideoPerception(VIDEOS, str(PKG / "yolov8n.pt"))
        _, rep = _time_edge(vp, ex, 1, 0)
        vp.close()
        sample.write_text(json.dumps(rep))
    report = json.loads(sample.read_text())
    log_path = BENCH_DIR / "_server_log.txt"
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    with open(log_path, "w") as lf:
        srv = subprocess.Popen([PY, "-m", "uvicorn", "signal_iq.api.main:app", "--host", "127.0.0.1",
                                "--port", str(port)], cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
    try:
        t0 = time.time()
        while True:
            try:
                if requests.get(base + "/health", timeout=1).status_code == 200:
                    break
            except requests.RequestException:
                pass
            if time.time() - t0 > 120:
                raise RuntimeError("server did not start")
            time.sleep(0.5)
        startup_s = time.time() - t0
        time.sleep(2.0)    # let start-up work settle
        sess = requests.Session()
        out = {"requests_per_endpoint": n, "warmup_discarded": warm, "client": "requests.Session (keep-alive), localhost",
               "server_startup_to_health_s": round(startup_s, 2),
               "report_payload_bytes": len(json.dumps(report)), "report_has_frames": bool(report.get("frames")),
               "endpoints": {}}

        def run(label, fn):
            t = []
            codes = set()
            for k in range(n + warm):
                t0 = time.perf_counter()
                r = fn()
                dt = time.perf_counter() - t0
                codes.add(r.status_code)
                if k >= warm:
                    t.append(dt)
            a = np.asarray(t) * 1000
            out["endpoints"][label] = {"p50_ms": round(float(np.percentile(a, 50)), 3),
                                       "p95_ms": round(float(np.percentile(a, 95)), 3),
                                       "max_ms": round(float(a.max()), 3), "mean_ms": round(float(a.mean()), 3),
                                       "n": int(a.size), "status_codes": sorted(codes)}
        run("GET /health", lambda: sess.get(base + "/health"))
        # report first so /signal and /metrics are in their edge-online (heavier) path
        sess.post(base + "/edge/report", json=report)
        run("GET /signal (edge reporting)", lambda: sess.get(base + "/signal"))
        run("GET /metrics (edge reporting)", lambda: sess.get(base + "/metrics"))
        run("POST /edge/report (with 4 frames)", lambda: sess.post(base + "/edge/report", json=report))
    finally:
        subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
    return out


# --------------------------------------------------------------------------- pytest
def section_pytest() -> dict:
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    t0 = time.time()
    p = subprocess.run([PY, "-m", "pytest", r"signal_iq\tests", "-v", "-p", "no:cacheprovider"], cwd=str(ROOT),
                       env=env, capture_output=True, text=True)
    wall = time.time() - t0
    text = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr.strip() else "")
    (BENCH_DIR / "pytest_output.txt").write_text(text, encoding="utf-8")
    m = re.search(r"=+ (.*?) in ([\d.]+)s", p.stdout.strip().splitlines()[-1])
    return {"command": r"python -m pytest signal_iq\tests -v -p no:cacheprovider", "exit_code": p.returncode,
            "summary_line": p.stdout.strip().splitlines()[-1], "pytest_reported_duration_s": float(m.group(2)) if m else None,
            "wall_clock_s_including_startup": round(wall, 2)}


# --------------------------------------------------------------------------- loc
SKIP = {"venv", "node_modules", "skills", "__pycache__", "build", ".git"}


def count(path: Path) -> tuple[int, int]:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:  # noqa: BLE001
        return 0, 0
    return len(lines), sum(1 for ln in lines if ln.strip())


def section_loc() -> dict:
    exts = {".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript/TSX", ".ino": "Arduino C++ (.ino)"}
    rows = {}
    for dirpath, dirnames, filenames in os.walk(PKG):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        rel = Path(dirpath).relative_to(PKG)
        for fn in filenames:
            ext = Path(fn).suffix
            if ext not in exts:
                continue
            parts = rel.parts
            if parts[:1] == ("frontend",):
                pkg = "frontend/src" if parts[1:2] == ("src",) else "frontend (config)"
            elif parts:
                pkg = parts[0] + ("/" + parts[1] if parts[0] == "firmware" and len(parts) > 1 else "")
            else:
                pkg = "(package root)"
            tot, nb = count(Path(dirpath) / fn)
            r = rows.setdefault((pkg, exts[ext]), {"files": 0, "lines": 0, "non_blank": 0})
            r["files"] += 1
            r["lines"] += tot
            r["non_blank"] += nb
    lines = ["# Lines of code (signal_iq/, measured)", "",
             "Counted by `bench.py --sections loc`: physical lines in `.py`, `.ts`, `.tsx`, `.ino` files under `signal_iq/`,",
             "excluding `venv/`, `node_modules/`, `skills/`, `__pycache__/`. \"Non-blank\" drops empty lines but keeps comments",
             "and docstrings (no comment stripping). `essentials/` and `signal_iq.zip` (older snapshots outside `signal_iq/`) are not counted.", "",
             "| Package / folder | Language | Files | Lines | Non-blank lines |", "|---|---|---:|---:|---:|"]
    tot = {}
    for (pkg, lang), r in sorted(rows.items()):
        lines.append(f"| {pkg} | {lang} | {r['files']} | {r['lines']} | {r['non_blank']} |")
        t = tot.setdefault(lang, [0, 0, 0])
        t[0] += r["files"]; t[1] += r["lines"]; t[2] += r["non_blank"]
    lines += ["", "## Totals by language", "", "| Language | Files | Lines | Non-blank lines |", "|---|---:|---:|---:|"]
    for lang, t in sorted(tot.items()):
        lines.append(f"| {lang} | {t[0]} | {t[1]} | {t[2]} |")
    # production vs tests split for Python
    prod = sum(r["non_blank"] for (p, l), r in rows.items() if l == "Python" and p != "tests")
    tst = sum(r["non_blank"] for (p, l), r in rows.items() if l == "Python" and p == "tests")
    lines += ["", f"Python non-blank lines outside `tests/`: {prod}; inside `tests/`: {tst}.", ""]
    (BENCH_DIR / "loc.md").write_text("\n".join(lines), encoding="utf-8")
    return {"written": "loc.md", "totals_by_language": {k: {"files": v[0], "lines": v[1], "non_blank": v[2]} for k, v in tot.items()},
            "python_non_blank_outside_tests": prod, "python_non_blank_tests": tst}


SECTIONS = {"machine": section_machine, "yolo": section_yolo, "rl": section_rl, "executor": section_executor,
            "env": section_env, "edge": section_edge, "api": section_api, "pytest": section_pytest, "loc": section_loc}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sections", default="all")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    names = list(SECTIONS) if args.sections == "all" else args.sections.split(",")
    result = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "command": " ".join(sys.argv)}
    for name in names:
        log(f"=== {name} ===")
        t0 = time.time()
        result[name] = SECTIONS[name]()
        result[name + "_section_wall_s"] = round(time.time() - t0, 1) if name != "machine" else None
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
