# Signal-IQ benchmarks (measured 2026-10-18)

All numbers below come from one run of `benchmarks\bench.py`; the raw output is `results.json`. Nothing here is estimated.

## How to read these numbers

- **CPU only.** The installed PyTorch is the CPU build (`2.11.0+cpu`, `torch.cuda.is_available()` = `False`). The RTX 3060 is present but is not usable by this install, so no GPU numbers exist. I did not install a CUDA build.
- **Placeholder clips.** The four `signal_iq\videos\road_*.mp4` files are dummy footage (1920x1080, 30 fps, ~14.5 s). Latency does not depend much on content, but detections per frame (and therefore NMS cost) do, so the numbers apply to this footage only.
- **Single machine, single run.** One run on one idle desktop; nothing else of mine was running. No repeated trials, **no confidence intervals**. Run-to-run variation of a few percent is likely; the tails (p95 / max) are the noisiest figures.
- **Latency, not accuracy.** Nothing here says anything about detection accuracy or control quality (see `project_facts.md` Section 5 for the SUMO evaluation).
- Median / p95 / mean are computed with NumPy over the stated number of samples (p95 = `np.percentile(x, 95)`, linear interpolation).

## Machine and software

| Item | Value |
|---|---|
| CPU | Intel Core i5-12400F, 6 cores / 12 threads, 2.5 GHz base (Win32_Processor) |
| RAM | 15.8 GB |
| GPU | NVIDIA GeForce RTX 3060 (not used: CPU-only torch) |
| OS | Windows 11 Home 10.0.26300 |
| Python | 3.11.0 |
| torch | 2.11.0+cpu (6 intra-op threads), `torch.cuda.is_available()` = False |
| ultralytics | 8.4.38 |
| stable-baselines3 | 2.8.0 |
| numpy | 2.4.4 |

## Commands

```
cd "D:\Signal-IQ FYP_Antigravity"
set PYTHONPATH=.
signal_iq\venv\Scripts\python.exe Docs\final_report\benchmarks\bench.py --sections all --out Docs\final_report\benchmarks\results.json
```

`--sections` accepts any comma-separated subset of `machine,yolo,rl,executor,env,edge,api,pytest,loc`. The test suite command run by the `pytest` section is `python -m pytest signal_iq\tests -v -p no:cacheprovider` (raw output: `pytest_output.txt`). `bench.py` starts and kills its own uvicorn server for the API section (port 8000 must be free).

## 1. YOLO inference latency (CPU, imgsz 640)

Method: 105 frames sampled at even spacing from `road_north.mp4` (436 frames, 1920x1080). The first 5 are warm-up and discarded; **100 frames are measured**. Frames are decoded beforehand, so decoding is not timed. "Raw predict" is `YOLO.predict(frame, imgsz=640, device="cpu", conf=0.40, iou=0.45)` wall-clock (includes letterbox resize from 1080p, inference, NMS). "Wrapper" is `VehicleDetector.detect(frame)` from `signal_iq.detection.detector` (same call plus the Python loop that filters to vehicle classes and builds the dict list; it uses the default imgsz of 640). Per-stage times come from Ultralytics' own `results[0].speed`.

| Model | Path | Median (ms) | p95 (ms) | Mean (ms) | Median FPS |
|---|---|---:|---:|---:|---:|
| YOLOv8n | raw predict | 30.5 | 37.8 | 31.3 | 32.8 |
| YOLOv8n | `VehicleDetector.detect` | 33.1 | 54.5 | 36.3 | 30.2 |
| YOLOv8m | raw predict | 145.0 | 178.7 | 153.2 | 6.9 |
| YOLOv8m | `VehicleDetector.detect` | 142.0 | 190.6 | 151.1 | 7.0 |

Stage medians (ms), raw predict: YOLOv8n preprocess 1.4 / inference 28.3 / postprocess 0.6; YOLOv8m preprocess 1.4 / inference 142.9 / postprocess 0.6. Max single-frame times: n 41.0 (raw) and 118.1 (wrapper); m 391.8 (raw) and 362.5 (wrapper).

Mean vehicles detected per frame (conf 0.40, vehicle classes only): YOLOv8n 12.0, YOLOv8m 17.4. The medium model finds about 45 % more vehicles on this footage, at about 4.7x the latency.

Reading: the wrapper and raw numbers for the same model differ by less than the spread between runs (the wrapper run of YOLOv8n has a few slow outliers); do not read the 2.6 ms median difference for YOLOv8n as wrapper overhead. A 1-second control tick with four approaches needs 8 inferences (two frames per approach, see Section 4): about 0.25 s of pure inference with YOLOv8n, about 1.2 s with YOLOv8m, which is why YOLOv8m does not fit a 1-second tick on this CPU.

## 2. RL decision latency

`RLPolicy.select(Snapshot)` after loading `signal_iq\models\rl_model.zip` (PPO, deterministic). 2,000 random but valid snapshots (seeded RNG): counts 0-25, queues <= counts, random holder, random clearance flag, green elapsed 0-60 s, since-green 0-120 s, hour 0-24. 20 extra warm-up calls discarded.

| Operation | n | Median | p95 | Mean |
|---|---:|---:|---:|---:|
| `RLPolicy.select` | 2,000 | 0.197 ms | 0.306 ms | 0.207 ms |
| `build_observation` alone | 2,000 | 0.006 ms | 0.006 ms | 0.006 ms |

Model load (`RLPolicy(...)` constructor, libraries already imported): 0.019 s in the full run. In an earlier smoke run of the same code (cold start) it took 20.2 s once; I did not investigate why (probably first-touch disk / antivirus / DLL loading), so treat start-up time as variable. The chosen actions over the 2,000 random snapshots were spread over all four approaches (514 / 436 / 524 / 526), a sanity check that the policy responds to its input.

## 3. PhaseExecutor and SUMO environment throughput

**PhaseExecutor.tick:** 100,000 ticks with random queue vectors and a random `request()` every 5th tick (the request is outside the timed region). Per-call timing with `perf_counter_ns` (adds roughly 0.1-0.2 us).

| Median | p95 | Mean | Max |
|---:|---:|---:|---:|
| 0.8 us | 1.1 us | 0.81 us | 126.7 us |

The whole 100k-tick loop took 0.10 s.

**TrafficSignalEnv / SUMO throughput:** one 1,200 s episode (240 decisions of 5 s), libsumo in-process, no GUI, `collect_metrics=False`, seed 0, actions from `ActuatedPolicy` (its cost is not in the step timing). Reset (includes starting SUMO and the 90 s warm-up) is reported separately.

| Profile | Reset incl. warm-up | 240 steps total | Env steps / s | Simulated s per wall s | Step latency median / p95 |
|---|---:|---:|---:|---:|---|
| morning_rush | 0.10 s | 0.217 s | 1,105 | 5,526 | 0.88 / 1.28 ms |
| night | 0.04 s | 0.046 s | 5,212 | 26,062 | 0.16 / 0.33 ms |

Sanity check that SUMO really simulated traffic (separate run, same settings, `collect_metrics=True`, morning_rush, seed 0): 601 vehicles completed/recorded, throughput 1,821 veh/h, max queue 14; the episode took 0.25 s. This confirms the step rate is real, not an empty network. SUMO is therefore never the bottleneck: real time is 1 s per tick, simulation costs well under 1 ms per tick.

## 4. Edge loop: seconds per tick

`EdgeController.step()` with no server (`client=None`), `RLPolicy`, `SimulatedOutput`, clock at 08:00. 2 warm-up ticks discarded, **30 ticks measured**. Ticks are run back-to-back (no sleeping), so the figure is compute time per tick; the real loop adds sleeping up to 1 s. The step includes perception, the RL decision (every 5th tick), PhaseExecutor, report building, and for video the annotation + JPEG encode of four 480-px frames.

| Perception | Median | p95 | Mean | Max | Ticks over 1 s |
|---|---:|---:|---:|---:|---:|
| Video, 4 clips, YOLOv8n | 0.331 s | 0.532 s | 0.375 s | 0.707 s | 0 / 30 |
| SUMO, night profile | 0.09 ms | 0.53 ms | 0.18 ms | 0.83 ms | 0 / 30 |

The video tick makes 8 YOLOv8n inferences on 1080p frames (a pair per approach) plus video decode; `perception.observe` accounts for essentially all of the step time (331 ms of 331 ms median). The report for the video case is 124,253 bytes of JSON (mostly base64 JPEG); for SUMO it is 993 bytes (no frames). With 0.33 s median and 0.71 s worst case, the YOLOv8n edge loop keeps the 1-second tick on this PC with about 3x headroom at the median. YOLOv8m was not run through the edge loop (the Section 1 numbers already rule it out: 8 x 145 ms = 1.16 s of inference alone).

## 5. API latency

Server: `uvicorn signal_iq.api.main:app` on 127.0.0.1:8000, started by the harness (became healthy 6.0 s after launch, YOLO model loaded in the lifespan hook). Client: `requests.Session` (keep-alive) on the same machine. 200 requests per endpoint after 10 discarded warm-up requests, sequential. `/signal` and `/metrics` were measured after an edge report had been posted, so they take the edge-online code path. The POST body is a real report produced by my own edge run on the four clips (YOLOv8n), including the four base64 frames (124,253 bytes). All 800 measured responses returned HTTP 200.

| Endpoint | p50 (ms) | p95 (ms) | max (ms) | mean (ms) |
|---|---:|---:|---:|---:|
| GET /health | 1.09 | 1.39 | 2.08 | 1.13 |
| GET /signal | 1.03 | 1.28 | 1.60 | 1.06 |
| GET /metrics | 1.07 | 1.35 | 1.52 | 1.10 |
| POST /edge/report (with frames) | 1.73 | 2.05 | 2.32 | 1.75 |

Localhost, sequential, one client: this measures server handling cost, not network latency and not concurrent load. The dashboard's WebSocket stream (`/ws/live`) was not benchmarked.

## 6. Test suite

`python -m pytest signal_iq\tests -v -p no:cacheprovider` from the project root: **21 passed, 0 failed, 0 skipped, in 0.97 s** (pytest-reported; 1.7 s wall-clock including interpreter start-up). Exit code 0. Per-test listing: `pytest_output.txt`. (`project_facts.md` quotes 7.5 s from an earlier run on the same suite; the difference is run-to-run / cache warmth, the code was not changed.)

## 7. Lines of code

See `loc.md` (counts physical lines, excluding `venv/`, `node_modules/`, `skills/`, `__pycache__/`). Totals under `signal_iq/`: Python 52 files / 6,040 lines (5,009 non-blank, of which 231 are in `tests/`), TypeScript + TSX 15 files / 909 lines (810 non-blank), Arduino sketch 1 file / 160 lines (142 non-blank). The Python total includes the legacy FYP-I scripts, the Pygame simulation and an ad-hoc image script in `test_img/`.

## Files in this folder

`bench.py` (harness), `results.json` (raw), `BENCHMARKS.md` (this file), `pytest_output.txt`, `loc.md`, `_sample_report.json` (the edge report used as the POST body in Section 5; contains 4 base64 JPEG frames from the placeholder clips).
