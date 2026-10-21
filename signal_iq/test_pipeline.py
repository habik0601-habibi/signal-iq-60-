import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ultralytics import YOLO
from controller.rule_based_controller import SignalController

# Load models
model = YOLO('yolov8m.pt')
controller = SignalController()

# Run detection on image
results = model(
    'test_img/test5.jpg',
    conf=0.25,
    iou=0.45,
    imgsz=1280,
    classes=[2, 3, 5, 7]
)

# Get frame dimensions
r = results[0]
frame_h, frame_w = r.orig_shape

# Divide frame into 4 vertical lanes
lane_width = frame_w // 4
lanes = {f"lane_{i}": [] for i in range(4)}

# Assign each detection to a lane
for box in r.boxes:
    x_center = float((box.xyxy[0][0] + box.xyxy[0][2]) / 2)
    lane_idx = min(int(x_center // lane_width), 3)
    lanes[f"lane_{lane_idx}"].append(box)

# Build state dict
state = {}
for lane_key, boxes in lanes.items():
    count = len(boxes)
    density = min(count / 5.0, 1.0)
    queue = sum(1 for b in boxes if float(b.xyxy[0][3]) > frame_h * 0.6)
    state[lane_key] = {
        "count": count,
        "density": density,
        "queue_length": queue
    }

# Get controller decision
decision = controller.decide(state)

print("\n--- YOLO Detection → Signal Decision ---")
for lane, green_time in decision.items():
    count = state[lane]['count']
    density = state[lane]['density']
    queue = state[lane]['queue_length']
    print(f"{lane}: {green_time}s green | vehicles={count} | density={density:.2f} | queue={queue}")