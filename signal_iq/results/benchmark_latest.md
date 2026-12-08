# Performance measurements (2026-12-08 15:12)

Machine: Intel64 Family 6 Model 151 Stepping 5, GenuineIntel, PyTorch 2.11.0+cu128, CUDA available. Frames 1920x1080.

## YOLO per frame (PER-01)

| Model | Mode | Mean ms | p95 ms | FPS |
|---|---|---|---|---|
| yolov8n | detect | 8.2 | 9.1 | 122.0 |
| yolov8n | track | 39.5 | 24.1 | 25.3 |
| yolov8n_bmd45 | detect | 8.2 | 9.9 | 122.0 |
| yolov8n_bmd45 | track | 11.1 | 14.7 | 90.1 |
| yolov8m | detect | 13.2 | 14.0 | 75.8 |
| yolov8m | track | 27.8 | 28.5 | 36.0 |

SRS PER-01 asks for 10 FPS on an RTX 3060 GPU.

## Edge perception cycle (four feeds, two frames each, ByteTrack, yolov8n fine-tuned on BMD-45)

Mean 300.7 ms, p95 435.9 ms per cycle. The edge runs one cycle per second, so this is the share of each second spent on vision.

## RL decision (PER-02: <= 200 ms)

Mean 0.2 ms, p95 0.3 ms over 500 decisions (observation + PPO forward pass).

## Server API, in-process (PER-05: p95 < 500 ms)

| Endpoint | Mean ms | p95 ms | Max ms |
|---|---|---|---|
| POST /edge/report | 2.3 | 2.4 | 62.6 |
| GET /intersections | 2.0 | 2.3 | 2.7 |
| GET /analytics (1 h) | 3.8 | 4.4 | 8.4 |
| GET /export/samples.csv | 3.4 | 3.9 | 4.9 |

In-process calls (FastAPI TestClient) exclude network time; on one machine or a LAN that adds about 1 ms.

Notes (added after the run):
- GPU run (RTX 3060, CUDA). The CPU-only figures are in benchmark_20261207_150431.md (yolov8n detect 27.6 ms, edge cycle 352 ms mean).
- The yolov8n "track" mean (39.5 ms) is above its p95 (24.1 ms) because a few first calls (tracker start-up) were slow; the p95 is the representative figure.
- The edge cycle barely changed from CPU (352 ms) to GPU (301 ms) because most of it is reading and decoding eight 1080p video frames and encoding the preview frames, not YOLO (8 inferences x ~10 ms).
