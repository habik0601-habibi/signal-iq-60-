import cv2
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ultralytics import YOLO
from controller.rule_based_controller import SignalController
from simulation.pygame_sim import IntersectionSim, Direction
import requests
import time

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
SAMPLE_EVERY    = 5
MAX_VEHICLES    = 30
CONF_THRESHOLD  = 0.25
VEHICLE_CLASSES = [2, 3, 5, 7]
BACKEND_URL     = "http://localhost:8000"

road_videos = {
    "Road_North": "videos/road_north.mp4",
    "Road_South": "videos/road_south.mp4",
    "Road_East":  "videos/road_east.mp4",
    "Road_West":  "videos/road_west.mp4",
}

road_to_lane = {
    "Road_North": "lane_0",
    "Road_East":  "lane_1",
    "Road_South": "lane_2",
    "Road_West":  "lane_3",
}

print("=" * 55)
print("  SIGNAL-IQ — Loading YOLOv8m...")
print("=" * 55)

model = YOLO('yolov8m.pt')

def analyze_road(video_path, road_name):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"  ERROR: Could not open {video_path}")
        return {"count": 0, "density": 0.0, "queue_length": 0, "peak": 0, "frames_sampled": 0}

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"\n[{road_name}] {total_frames} frames | {fps:.1f} FPS")

    frame_counts = []
    frame_num = 0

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
        frame_num += 1

    cap.release()

    if not frame_counts:
        return {"count": 0, "density": 0.0, "queue_length": 0, "peak": 0, "frames_sampled": 0}

    avg_count  = sum(frame_counts) / len(frame_counts)
    peak_count = max(frame_counts)
    density    = min(avg_count / MAX_VEHICLES, 1.0)
    high_frames  = [c for c in frame_counts if c >= avg_count]
    queue_length = round(sum(high_frames) / len(high_frames)) if high_frames else 0

    print(f"  → avg={avg_count:.1f} | density={density:.2f} | queue={queue_length} | peak={peak_count}")

    return {
        "count":          round(avg_count, 2),
        "density":        round(density, 3),
        "queue_length":   queue_length,
        "peak":           peak_count,
        "frames_sampled": len(frame_counts)
    }

# ─────────────────────────────────────────
# STEP 1 — ANALYZE VIDEOS
# ─────────────────────────────────────────
road_states = {}
for road_name, video_path in road_videos.items():
    state = analyze_road(video_path, road_name)
    road_states[road_name] = state

# ─────────────────────────────────────────
# STEP 2 — CONTROLLER DECISION
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("  CONTROLLER DECISION")
print("=" * 55)

lane_states = {
    road_to_lane[road]: state
    for road, state in road_states.items()
}

controller = SignalController()
decision   = controller.decide(lane_states)

print(f"\n{'Road':<15} {'Lane':<10} {'Green Time':>10} {'Vehicles':>10} {'Density':>10}")
print("-" * 57)
for road, lane in road_to_lane.items():
    green = decision.get(lane, 10)
    s = road_states[road]
    print(f"{road:<15} {lane:<10} {green:>8}s {s['count']:>10} {s['density']:>10.2f}")

# ─────────────────────────────────────────
# STEP 3 — SEND TO BACKEND API
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("  UPDATING BACKEND WITH REAL DATA...")
print("=" * 55)

try:
    # Update green times in backend
    for lane, green_time in decision.items():
        payload = {"lane_id": lane, "duration": green_time}
        response = requests.post(f"{BACKEND_URL}/override", json=payload, timeout=5)
        if response.status_code == 200:
            print(f"  ✓ {lane} set to {green_time}s")
        else:
            print(f"  ✗ Failed to update {lane}")
except Exception as e:
    print(f"  ✗ Backend connection failed: {e}")
    print("  → Frontend will show default values")

# ─────────────────────────────────────────
# STEP 4 — CALCULATE SPAWN RATES
# ─────────────────────────────────────────
def density_to_spawn_interval(density):
    min_interval = 20
    max_interval = 90
    interval = int(max_interval - (density * (max_interval - min_interval)))
    return max(min_interval, interval)

spawn_intervals = {}
vehicle_counts_display = {}

for road, lane in road_to_lane.items():
    density = road_states[road]['density']
    count = road_states[road]['count']
    spawn_intervals[lane] = density_to_spawn_interval(density)
    vehicle_counts_display[lane] = round(count)
    print(f"  {road} ({lane}): {round(count)} vehicles | spawn every {spawn_intervals[lane]} frames")

# ─────────────────────────────────────────
# STEP 5 — LAUNCH PYGAME SIMULATION
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("  LAUNCHING SIMULATION...")
print("  (Close window or press ESC to exit)")
print("=" * 55)

sim = IntersectionSim()
sim.set_vehicle_counts(vehicle_counts_display)

# Initial signal state from controller decision
sorted_lanes = sorted(decision.items(), key=lambda x: x[1], reverse=True)
initial_green_lane = sorted_lanes[0][0]

initial_signal_state = {}
for lane, green_time in decision.items():
    if lane == initial_green_lane:
        initial_signal_state[lane] = {"signal": "GREEN", "remaining": float(green_time)}
    else:
        initial_signal_state[lane] = {"signal": "RED", "remaining": 0.0}

sim.set_signal_state(initial_signal_state)

# Phase management
phase_order   = [lane for lane, _ in sorted_lanes]
phase_index   = 0
phase_timer   = decision[phase_order[0]]
YELLOW_TIME   = 3
yellow_active = False
yellow_timer  = 0

import pygame
sim._init_pygame()
sim._running = True
clock = pygame.time.Clock()
FPS   = 30

while sim._running:
    if not sim._handle_events():
        break

    phase_timer -= 1 / FPS

    if yellow_active:
        yellow_timer -= 1 / FPS
        if yellow_timer <= 0:
            yellow_active = False
            phase_index   = (phase_index + 1) % len(phase_order)
            current_lane  = phase_order[phase_index]
            phase_timer   = decision[current_lane]

            new_state = {}
            for lane in decision:
                if lane == current_lane:
                    new_state[lane] = {"signal": "GREEN", "remaining": float(decision[lane])}
                else:
                    new_state[lane] = {"signal": "RED", "remaining": 0.0}
            sim.set_signal_state(new_state)

    elif phase_timer <= 0:
        yellow_active = True
        yellow_timer  = YELLOW_TIME
        current_lane  = phase_order[phase_index]
        new_state = {}
        for lane in decision:
            if lane == current_lane:
                new_state[lane] = {"signal": "YELLOW", "remaining": float(YELLOW_TIME)}
            else:
                new_state[lane] = {"signal": "RED", "remaining": 0.0}
        sim.set_signal_state(new_state)

    else:
        current_lane = phase_order[phase_index]
        current_state = {}
        for lane in decision:
            if lane == current_lane:
                current_state[lane] = {"signal": "GREEN", "remaining": round(phase_timer)}
            else:
                current_state[lane] = {"signal": "RED", "remaining": 0.0}
        sim.set_signal_state(current_state)

    # Spawn cars based on real density
    sim._frame_count += 1
    for direction in Direction:
        lane_key = f"lane_{direction.value - 1}"
        interval = spawn_intervals.get(lane_key, 45)
        sim._spawn_counters[direction] += 1
        if sim._spawn_counters[direction] >= interval:
            sim._spawn_counters[direction] = 0
            sim._spawn_car(direction)

    for car in sim._cars:
        sim._update_car(car)
    sim._cars = [c for c in sim._cars if not sim._is_past_intersection(c)]

    sim._screen.fill((30, 30, 30))
    sim._draw_road()
    sim._draw_signals()
    sim._draw_cars()
    sim._draw_lane_labels()
    sim._draw_hud()
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
print("\nSimulation ended.")