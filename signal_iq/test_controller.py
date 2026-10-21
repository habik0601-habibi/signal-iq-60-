import sys
import os

# Add parent directory to path so 'signal_iq' module is found
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller.rule_based_controller import SignalController

state = {
    "lane_0": {"count": 5, "density": 0.8, "queue_length": 4},
    "lane_1": {"count": 2, "density": 0.3, "queue_length": 1},
    "lane_2": {"count": 7, "density": 0.9, "queue_length": 6},
    "lane_3": {"count": 1, "density": 0.1, "queue_length": 0},
}

controller = SignalController()
decision = controller.decide(state)

print("\n--- Signal Controller Decision ---")
for lane, green_time in decision.items():
    density = state[lane]['density']
    count = state[lane]['count']
    queue = state[lane]['queue_length']
    print(f"{lane}: {green_time}s green | count={count} | density={density} | queue={queue}")