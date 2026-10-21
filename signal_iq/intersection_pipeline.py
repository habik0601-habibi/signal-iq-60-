import cv2
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ultralytics import YOLO
from controller.rule_based_controller import SignalController

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
SAMPLE_EVERY   = 5       # process every 5th frame
MAX_VEHICLES   = 30      # expected max vehicles per frame on one road
CONF_THRESHOLD = 0.25
VEHICLE_CLASSES = [2, 3, 5, 7]  # car, motorcycle, bus, truck

# ─────────────────────────────────────────
# ROAD VIDEOS — one per approach
# ─────────────────────────────────────────
road_videos = {
    "Road_North": "videos/road_north.mp4",
    "Road_South": "videos/road_south.mp4",
    "Road_East":  "videos/road_east.mp4",
    "Road_West":  "videos/road_west.mp4",
}

# ─────────────────────────────────────────
# STEP 1 — LOAD MODEL
# ─────────────────────────────────────────
print("Loading YOLOv8m...")
model = YOLO('yolov8m.pt')
print("Model loaded.\n")

# ─────────────────────────────────────────
# STEP 2 — ANALYZE EACH ROAD VIDEO
# ─────────────────────────────────────────
def analyze_road(video_path, road_name):
    """
    Process a video clip and return traffic state for that road.
    Returns: dict with count, density, queue_length
    """
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f"  ERROR: Could not open {video_path}")
        return {"count": 0, "density": 0.0, "queue_length": 0}

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps          = cap.get(cv2.CAP_PROP_FPS)
    duration     = total_frames / fps if fps > 0 else 0

    print(f"  Analyzing {road_name}: {total_frames} frames | {fps:.1f} FPS | {duration:.1f}s")

    frame_counts = []
    frame_num    = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if frame_num % SAMPLE_EVERY == 0:
            results = model(
                frame,
                conf=CONF_THRESHOLD,
                classes=VEHICLE_CLASSES,
                verbose=False,
                imgsz=640
            )
            count = len(results[0].boxes)
            frame_counts.append(count)
            print(f"    Frame {frame_num:4d} → {count} vehicles")

        frame_num += 1

    cap.release()

    if not frame_counts:
        return {"count": 0, "density": 0.0, "queue_length": 0}

    avg_count  = sum(frame_counts) / len(frame_counts)
    peak_count = max(frame_counts)
    density    = min(avg_count / MAX_VEHICLES, 1.0)

    # Estimate queue as vehicles seen during peak congestion moments
    high_frames  = [c for c in frame_counts if c >= avg_count]
    queue_length = round(sum(high_frames) / len(high_frames)) if high_frames else 0

    return {
        "count":        round(avg_count, 2),
        "density":      round(density, 3),
        "queue_length": queue_length,
        "peak":         peak_count,
        "frames_sampled": len(frame_counts)
    }


# ─────────────────────────────────────────
# STEP 3 — RUN ANALYSIS ON ALL ROADS
# ─────────────────────────────────────────
print("=" * 55)
print("  SIGNAL-IQ — INTERSECTION ANALYSIS")
print("=" * 55)

road_states = {}

for road_name, video_path in road_videos.items():
    print(f"\n[{road_name}]")
    state = analyze_road(video_path, road_name)
    road_states[road_name] = state
    print(f"  → avg={state['count']} vehicles | "
          f"density={state['density']:.2f} | "
          f"queue={state['queue_length']} | "
          f"peak={state['peak']}")

# ─────────────────────────────────────────
# STEP 4 — CONTROLLER DECISION
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("  CONTROLLER DECISION")
print("=" * 55)

controller = SignalController()
decision   = controller.decide(road_states)

# Sort by green time descending
sorted_decision = sorted(decision.items(), key=lambda x: x[1], reverse=True)

print(f"\n{'Road':<15} {'Green Time':>10} {'Vehicles':>10} {'Density':>10} {'Queue':>8}")
print("-" * 55)
for road, green_time in sorted_decision:
    s = road_states[road]
    print(f"{road:<15} {green_time:>8}s {s['count']:>10} {s['density']:>10.2f} {s['queue_length']:>8}")

print("\n✅ Pipeline complete.")
print(f"   Busiest road : {sorted_decision[0][0]} → {sorted_decision[0][1]}s green")
print(f"   Lightest road: {sorted_decision[-1][0]} → {sorted_decision[-1][1]}s green")