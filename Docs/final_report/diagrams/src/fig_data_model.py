import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL
NL = chr(10)
c = Canvas(10, 12.3)

c.region(0.1, 0.25, 9.8, 6.75, "In memory (edge process, server process)", kind="edge", alpha=0.18)
snap = c.classbox(0.25, 0.95, 2.7, "Snapshot", stereo="dataclass", kind="edge",
                  attrs=["counts: list", "queues: list", "green_approach: int", "in_clearance: bool", "green_elapsed: float",
                         "since_green: list", "hour: float"])
dec = c.classbox(3.65, 0.95, 2.5, "Decision", kind="edge",
                 attrs=["approach: int", "lane: str", "keep: bool", "at: float", "counts: list", "queues: list"])
rep = c.classbox(6.7, 0.95, 3.1, "EdgeReport", kind="server",
                 attrs=["intersection_id: str", "ts: float", "mode: str", "policy: str", "control: str", "phase: str",
                        "green_lane: str", "signal_state: dict", "lanes: dict", "decision: dict", "hardware: dict",
                        "frames: dict"])
lane = c.classbox(6.7, 5.0, 3.1, "LaneReport", kind="server", attrs=["count, queue: float", "avg_wait: float", "passed: int"])
cmd = c.classbox(3.65, 3.85, 2.5, "Command", kind="ui",
                 attrs=["id: int", "type: str", "lane: int", "duration: int", "expires: float", "issued: float"])
c.text(0.3, 4.15, "Server (AppState) keeps" + NL + "the latest EdgeReport," + NL + "Command and JPEG frame" + NL + "per intersection.",
       ha="left", va="top", italic=True, color="#4A5568")

c.arrow([snap.at("r", 0.3), dec.at("l", 0.3)], head="open", dashed=True, label="select", lpos=0.5, loff=(0, -0.27))
c.arrow([dec.at("r", 0.3), rep.at("l", 0.3)], head="open", label="0..1", lpos=0.5, loff=(0, -0.27))
c.arrow([rep.at("b", 0.5), lane.at("t", 0.5)], head="none", tail="dia_f", label="1 : 4", lpos=0.62, loff=(0.55, 0))
c.arrow([cmd.at("r", 0.2), (6.7, cmd.y + 0.2 * cmd.h)], head="open", dashed=True, label="reply", lpos=0.5, loff=(0, -0.27))

# files on disk
c.region(0.1, 7.3, 9.8, 4.55, "Files on disk", kind="train", alpha=0.18)
dp = c.classbox(0.25, 8.0, 2.7, "DemandProfile", stereo="JSON, optional", kind="train",
                attrs=["name: str", "rates: [N, E, S, W]", "hour_start: float", "hour_end: float"])
st = c.classbox(3.65, 8.0, 2.5, "SUMO temp files", kind="percep", attrs=["routes_*.rou.xml", "tripinfo_*.xml"])
ev = c.classbox(6.7, 8.0, 3.1, "EvaluationResult", stereo="JSON", kind="train",
                attrs=["period: str", "controller: str", "avg_wait, p95_wait", "max_wait, max_queue", "throughput_vph", "vehicles"])
mz = c.classbox(3.65, 10.3, 2.5, "rl_model.zip", stereo="PPO model", kind="train", attrs=["MlpPolicy 128x128"])
c.arrow([dp.at("r", 0.4), st.at("l", 0.4)], head="open", dashed=True, label="routes", lpos=0.5, loff=(0, -0.27))
c.arrow([st.at("r", 0.4), ev.at("l", 0.4)], head="open", dashed=True, label="stats", lpos=0.5, loff=(0, -0.27))
c.arrow([st.at("b", 0.5), mz.at("t", 0.5)], head="open", dashed=True, label="train", lpos=0.5, loff=(0.45, 0))
c.text(0.3, 12.0, "No database: all runtime data is in memory or in these files.", ha="left", italic=True, color="#4A5568")
c.save(os.path.join(HERE, "..", "fig_data_model.png"))
