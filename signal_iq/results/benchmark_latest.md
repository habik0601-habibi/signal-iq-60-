# Performance measurements (2026-12-07 15:04)

Machine: Intel Core i5-12400F (6 cores), 16 GB RAM, PyTorch 2.11.0+cpu, CUDA not available (CPU only). Frames 1920x1080.

## YOLO per frame (PER-01)

| Model | Mode | Mean ms | p95 ms | FPS |
|---|---|---|---|---|
| yolov8n.pt | detect | 27.6 | 30.3 | 36.2 |
| yolov8n.pt | track | 34.6 | 34.0 | 28.9 |
| yolov8m.pt | detect | 136.6 | 143.1 | 7.3 |
| yolov8m.pt | track | 141.0 | 148.7 | 7.1 |

SRS PER-01 asks for 10 FPS on an RTX 3060 GPU; these numbers are CPU-only.

## Edge perception cycle (four feeds, two frames each, ByteTrack, yolov8n)

Mean 352.2 ms, p95 511.4 ms per cycle. The edge runs one cycle per second, so this is the share of each second spent on vision.

## RL decision (PER-02: <= 200 ms)

Mean 0.2 ms, p95 0.2 ms over 500 decisions (observation + PPO forward pass).

## Server API, in-process (PER-05: p95 < 500 ms)

| Endpoint | Mean ms | p95 ms | Max ms |
|---|---|---|---|
| POST /edge/report | 2.3 | 2.2 | 83.6 |
| GET /intersections | 1.7 | 1.9 | 2.2 |
| GET /analytics (1 h) | 3.5 | 4.4 | 4.7 |
| GET /export/samples.csv | 3.0 | 3.5 | 4.3 |

In-process calls (FastAPI TestClient) exclude network time; on one machine or a LAN that adds about 1 ms.

## Dashboard load (PER-06: < 5 s)

Measured in the browser on 2026-12-07 (localhost, development build, browser cache warm), 5 loads:
page ready in 31-89 ms, live figures from the server on screen in 58-141 ms. A first, uncached load
reached the browser's load event in 260 ms. A production build would be smaller and faster.
