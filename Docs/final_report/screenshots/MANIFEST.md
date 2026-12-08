# Screenshot manifest

All images are real captures of the running system; nothing is mocked or edited. Every image was opened and checked after capture.

## Final report set (captured 2026-12-08, used in Chapter 4 and Appendix A)

Running system: central server, edge `int-001` (SUMO, PPO), edge `int-002` (SUMO, estimated Islamabad daytime profile), edge `cam-001` (four recorded Safe City clips, fine-tuned YOLOv8n on the GPU), dashboard on port 3000 (as started by `start_all.BAT`). Signed in as the demo operator. Captured with headless Microsoft Edge over the DevTools protocol at device scale 1.5.

| File | What it shows | Used as |
|---|---|---|
| `final_home.png` | Home page after sign-in: summary cards and one card per junction (three live, the rest static demo entries) | Figure ui_home (Ch 4.5.1); Appendix A M1 |
| `final_detail.png` | Intersection detail page of a simulated junction: approach tiles, decision panel, signal phases, controls | Figure m2 (Appendix A, M2) |
| `final_live_sim.png` | Live junction page, simulated tab, captured during priority green for an ambulance sent from the dashboard (`/simulation/emergency`) | Figure ui_live_sim (Ch 4.5.2) |
| `final_live_footage.png` | Live junction page, footage tab: four camera views with detections, per-lane counts, shadow-mode banner | Figure ui_live_footage (Ch 4.5.3) |
| `final_lane_editor.png` | Lane-region editor open on a still camera frame (crop of the editor) | Figure ui_lanes (Ch 4.5.3) |
| `final_analytics.png` | Analytics page: summary counts, charts, congestion heatmap, export buttons (full page) | Figure ui_analytics (Ch 4.5.4) |

## 60 % report set (captured 2026-10-18, no longer used in the final report)

## How they were taken

- Servers: central server `python -m uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000` (project root, `PYTHONPATH=.`) and dashboard `npm start` in `signal_iq\frontend` (port 3000).
- Web pages (all `.png` except `sumo_gui.png`): headless Microsoft Edge driven over the DevTools protocol, viewport **1280 px wide** (900 px high; "full page" images are 1280 x page height), device scale 1. The in-app browser pane could only return downscaled (800 px) images that cannot be saved to disk, so it was used only for a visual check.
- Footage: the four `signal_iq\videos\road_*.mp4` clips are **placeholder footage** (not the real Safe City clips), so the video tiles and YOLO boxes show dummy data.
- Shadow-mode detector: `yolov8n.pt` (the default `yolov8m.pt` cannot keep the 1-second tick on this CPU-only PC; see `..\benchmarks\BENCHMARKS.md`).
- SUMO runs used `--hour 8` so the dashboard clock reads about 08:0x. Shadow mode has no `--hour`, so its clock shows the real PC time (21:16).
- The dashboard's three other intersections (Zero Point, Peshawar Mor, Koral) are static demo entries; only Faizabad (`int-001`) is live.

## Files

| File | What it shows | State / command | Caption suggestion |
|---|---|---|---|
| `dashboard_home.png` | Home page: system-wide average wait, throughput, uptime cards and the four intersection cards; Faizabad Interchange card shows the green "Autonomous" status | Edge: `python -m signal_iq.edge.edge_runner --sumo morning_rush --hour 8` (about 2 min in). Page `http://localhost:3000` | Figure: Dashboard home page. The Faizabad card reflects the live edge controller; the other three cards are static demo entries. |
| `detail_simulation.png` | Full intersection detail page, SUMO mode: header badge "Autonomous · RL agent (PPO)", mode banner "Closed-loop SUMO simulation", four detection-zone tiles (bars = vehicles/stopped in the 80 m zone), Edge Decision panel (controller, latest decision, decision count), canvas digital twin, signal phases, preemption controls | Same edge command as above, click the Faizabad card | Figure: Intersection detail page in closed-loop simulation mode. |
| `detail_simulation_top.png`, `detail_simulation_bottom.png` | The same page as two 1280x900 viewport shots (top, and scrolled to the bottom) | Same state, taken a few seconds apart so numbers differ slightly from the full-page image | Use if a full-page image is too tall for the layout. |
| `detail_shadow.png` | Intersection detail page in shadow mode: banner "Shadow mode", tiles show YOLO-annotated frames from the four clips (green boxes, vehicles / stopped / wait text), RL decisions shown on the twin | `python -m signal_iq.edge.edge_runner --video signal_iq\videos\road_north.mp4 ...road_east.mp4 ...road_south.mp4 ...road_west.mp4 --yolo signal_iq\yolov8n.pt` (paths relative to project root) | Figure: Shadow mode: YOLOv8n detections on four approach feeds drive the RL policy; decisions are displayed, not applied. |
| `detail_shadow_top.png`, `detail_shadow_bottom.png` | Viewport shots of the shadow page (top, bottom) | Same command | As above. |
| `yolo_frame_north_raw.jpg`, `yolo_frame_south_raw.jpg` | Extra: the exact 480-px annotated JPEGs the edge sends to the server (`GET /edge/int-001/frame/lane_0` and `lane_2`), so the boxes are legible. Overlay text reads "vehicles N  stopped M" | Same shadow-mode run; fetched with curl | Figure: Annotated frame sent by the edge: detected vehicles (green boxes) and stopped-vehicle count. |
| `detail_override.png` | Badge "Manual override" (amber); North holds green (about 9 s after the click, after the yellow/all-red clearance), others red; twin agrees | SUMO run; clicked "Prioritize North" (30 s override), screenshot about 9 s later | Figure: Operator override: "Prioritize North" preempts the AI; the safety layer still enforces clearance. |
| `detail_allred.png` | Badge "All-red hold"; all four phases red in the list and on the twin | SUMO run; clicked "Engage All-Red Emergency Phase", screenshot about 7 s later | Figure: All-red emergency hold: every approach is red until the operator resumes AI control. |
| `detail_edge_offline.png` | No edge running: badge "Edge controller offline", banner with the command to start one, tiles fall back to recorded video with 0 counts, "Edge Decision" panel says decisions appear when an edge is online, All-Red button disabled, twin shows the server's standalone demo cycle | All edge processes stopped, screenshot more than 6 s later (edge counts as offline after 5 s) | Figure: Dashboard when the edge controller is unreachable. |
| `api_docs.png` | FastAPI Swagger page `http://localhost:8000/docs`: 10 endpoints (POST /analyze, GET /signal, POST /override, /override/all-red, /override/release, POST /edge/report, GET /edge/{id}/frame/{lane}, GET /intersections, GET /metrics, GET /health) and the schema list | Server running | Figure: Central server REST API (auto-generated OpenAPI page). `/ws/live` (WebSocket) does not appear in Swagger. |
| `sumo_gui.png` | The native sumo-gui window (SUMO 1.27.1) of the closed-loop demo: four-arm junction, vehicles (yellow), detection zones (cyan), 50 vehicles in the status bar, TraCI connected | `python -m signal_iq.edge.edge_runner --sumo morning_rush --hour 8 --gui`. Captured with a PowerShell screen-region copy of the sumo-gui window (1280x800 at the screen origin, zoomed in with the mouse wheel). The window opens with a white background; signal colours at the junction are too small to read at this zoom | Figure: sumo-gui running the closed-loop demo with the trained agent controlling the junction. |

## Behaviours noticed while capturing (not fixed)

- In shadow mode a lane's tile occasionally shows "Vehicles: 0 · Stopped: 0" for one tick while the picture still shows the previous annotated frame (seen once in `detail_shadow_top.png`, South tile; 4 of 60 sampled one-second messages had a zero count in some lane, one lane at a time). Likely the clip-loop wrap-around returning no frame. That zero is fed to the RL policy as a real observation.
- The "YOLO live / Simulated / Recorded" pill overlaps the bar chart or picture in each tile.
- The signal-phase list shows a remaining time such as "≤55s" for a 30 s operator override; it shows the maximum-green bound, not the override length.
