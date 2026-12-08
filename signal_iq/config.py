"""
signal_iq/config.py
-------------------
Central configuration for all Signal-IQ constants, thresholds, and parameters.
All magic numbers across the project reference this module.
"""

# ---------------------------------------------------------------------------
# Detection settings
# ---------------------------------------------------------------------------
YOLO_MODEL_PATH: str = "yolov8m.pt"           # YOLOv8 medium weights
YOLO_CONFIDENCE_THRESHOLD: float = 0.40       # Minimum detection confidence
YOLO_IOU_THRESHOLD: float = 0.45             # NMS IoU threshold
YOLO_DEVICE: str = "auto"                     # "auto" (GPU if PyTorch sees one, else CPU), "cpu", "cuda", "mps"

VEHICLE_CLASSES: list[str] = [
    "car", "truck", "bus", "motorcycle", "bicycle",
    "rickshaw",   # only the BMD-45 fine-tuned model has this class (auto-rickshaw / qingqi)
]

# ---------------------------------------------------------------------------
# Lane mapping
# ---------------------------------------------------------------------------
DEFAULT_NUM_LANES: int = 4
STOP_LINE_RATIO: float = 0.85   # Fraction of lane height where stop line sits
                                 # Vehicles beyond this are in queue

# ---------------------------------------------------------------------------
# State extraction
# ---------------------------------------------------------------------------
MAX_VEHICLES_PER_LANE: int = 20   # Used for density normalisation
# Density label per approach from the vehicle count in its camera zone (80 m, two
# lanes holds ~20-23 vehicles; the SRS 10/25 thresholds assumed a longer ROI).
DENSITY_MEDIUM_AT: int = 8
DENSITY_HIGH_AT: int = 15

# ---------------------------------------------------------------------------
# Signal timing (seconds)
# ---------------------------------------------------------------------------
MIN_GREEN_TIME: int = 10
MAX_GREEN_TIME: int = 60
YELLOW_DURATION: int = 3
ALL_RED_DURATION: int = 1         # Safety all-red between phases

# ---------------------------------------------------------------------------
# Rule-based controller weights (must sum to 1.0)
# ---------------------------------------------------------------------------
WEIGHT_DENSITY: float = 0.4
WEIGHT_QUEUE: float = 0.4
WEIGHT_COUNT: float = 0.2

# ---------------------------------------------------------------------------
# Emergency override
# ---------------------------------------------------------------------------
EMERGENCY_CLASS: str = "emergency"
EMERGENCY_CONFIDENCE_THRESHOLD: float = 0.85
EMERGENCY_CONSECUTIVE_FRAMES: int = 3        # Frames needed to trigger override
EMERGENCY_GREEN_DURATION: int = 30           # Seconds granted to emergency lane
# Detector classes treated as emergency vehicles.  The pretrained COCO model has
# none of these; a model fine-tuned with any of them triggers priority automatically.
EMERGENCY_CLASSES: list[str] = ["emergency", "ambulance", "fire_truck", "fire truck", "police"]
EMERGENCY_MIN_GREEN: int = 10                # Emergency green lasts at least this long ...
EMERGENCY_CLEAR_AFTER: int = 3               # ... then ends once the vehicle is unseen this many seconds

# ---------------------------------------------------------------------------
# Simulation (Pygame)
# ---------------------------------------------------------------------------
SIM_WINDOW_WIDTH: int = 900
SIM_WINDOW_HEIGHT: int = 900
SIM_FPS: int = 30
SIM_ROAD_WIDTH: int = 160           # Width of each road arm (pixels)
SIM_CAR_WIDTH: int = 18
SIM_CAR_HEIGHT: int = 30
SIM_CAR_SPEED: int = 2             # Pixels per frame when green
SIM_SPAWN_INTERVAL_FRAMES: int = 45  # Frames between car spawns per lane

# Colours (R, G, B)
SIM_COLOR_BG: tuple = (30, 30, 30)
SIM_COLOR_ROAD: tuple = (60, 60, 60)
SIM_COLOR_LINE: tuple = (200, 200, 200)
SIM_COLOR_GREEN: tuple = (50, 220, 50)
SIM_COLOR_RED: tuple = (220, 50, 50)
SIM_COLOR_YELLOW: tuple = (220, 180, 50)
SIM_COLOR_CAR: tuple = (100, 160, 240)
SIM_COLOR_CAR_EMERGENCY: tuple = (255, 80, 80)

# ---------------------------------------------------------------------------
# RL environment
# ---------------------------------------------------------------------------
from pathlib import Path as _Path

_PKG_ROOT = _Path(__file__).resolve().parent

RL_NUM_LANES: int = 4                 # One signal phase per approach (N, E, S, W)
RL_DECISION_INTERVAL: int = 5         # Seconds between agent decisions
RL_EPISODE_SECONDS: int = 1200        # Simulated seconds per training episode
RL_OBS_NOISE: float = 0.10            # Detection noise injected during training
RL_MODEL_PATH: str = str(_PKG_ROOT / "models" / "rl_model.zip")      # PPO agent (deployed by default)
RL_DQN_PATH: str = str(_PKG_ROOT / "models" / "rl_dqn.zip")          # DQN agent (SRS M-12 asks for both)
RESULTS_DIR: str = str(_PKG_ROOT / "results")
DEMAND_PROFILES_PATH: str = str(_PKG_ROOT / "data" / "demand_profiles.json")

# SUMO simulation
MAX_COUNT_NORM: int = 20              # Vehicle count that maps to 1.0 in observations
DETECTION_ZONE_M: float = 80.0        # Camera field of view along each approach (metres)
SUMO_WARMUP_S: int = 90               # Unrecorded seconds before each episode's metrics start

# ---------------------------------------------------------------------------
# Edge / central server
# ---------------------------------------------------------------------------
INTERSECTION_ID: str = "int-001"
SERVER_URL: str = "http://127.0.0.1:8000"   # not "localhost": on Windows that name can take 0.4-2 s to connect (IPv6 first)
EDGE_OFFLINE_AFTER: float = 5.0       # Seconds without a report before edge is "offline"
CAMERA_RECONNECT_S: float = 5.0       # Retry interval for a lost live camera (FR-01: within 30 s)

# ---------------------------------------------------------------------------
# Data logging and alerts (central server)
# ---------------------------------------------------------------------------
DATA_DIR: str = str(_PKG_ROOT / "data")
DB_PATH: str = str(_PKG_ROOT / "data" / "signal_iq.db")
DB_SAMPLE_EVERY_S: float = 5.0        # One stored row per approach every this many seconds
CONGESTION_QUEUE: int = 12            # Stopped vehicles on one approach that count as congestion ...
CONGESTION_HOLD_S: float = 30.0       # ... when it lasts this long

# ---------------------------------------------------------------------------
# Dashboard login (role-based access)
# ---------------------------------------------------------------------------
AUTH_ENABLED: bool = True
USERS_PATH: str = str(_PKG_ROOT / "data" / "users.json")
SECRET_PATH: str = str(_PKG_ROOT / "data" / "secret.key")
SETTINGS_PATH: str = str(_PKG_ROOT / "data" / "settings.json")   # admin-editable alert thresholds
LANE_REGIONS_PATH: str = str(_PKG_ROOT / "data" / "lane_regions.json")   # lane polygons per camera (M-03)
TOKEN_HOURS: float = 12.0
ROLES: list[str] = ["viewer", "operator", "admin"]   # each role can do everything the previous one can
# Demo accounts created on first start when data/users.json does not exist.
# Change them (python -m signal_iq.tools.users) before any real deployment.
DEFAULT_USERS: dict[str, tuple[str, str]] = {
    "admin": ("signaliq-admin", "admin"),
    "operator": ("signaliq-operator", "operator"),
    "viewer": ("signaliq-viewer", "viewer"),
}

# ---------------------------------------------------------------------------
# RL model checkpoints
# ---------------------------------------------------------------------------
CHECKPOINT_DIR: str = str(_PKG_ROOT / "models" / "checkpoints")
CHECKPOINTS_KEPT: int = 3

# ---------------------------------------------------------------------------
# Arduino signal controller (serial)
# ---------------------------------------------------------------------------
ARDUINO_BAUD: int = 115200
ARDUINO_WATCHDOG_S: int = 5           # Firmware falls back to a fixed timer after this

# ---------------------------------------------------------------------------
# FastAPI
# ---------------------------------------------------------------------------
API_HOST: str = "0.0.0.0"
API_PORT: int = 8000
API_WS_INTERVAL: float = 1.0          # WebSocket broadcast interval (seconds)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_LEVEL: str = "INFO"
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
