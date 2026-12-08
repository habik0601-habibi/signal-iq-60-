import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas

c = Canvas(10, 9.2)

# ---------------- edge node
edge = c.region(2.4, 0.3, 3.4, 6.95, "Edge node (EdgeController)", kind="edge", alpha=0.25, lw=2.2)
per = c.box(2.6, 0.95, 3.0, 1.0, "YOLO + ByteTrack | SUMO", kind="percep", head="Perception")
pol = c.box(2.6, 2.55, 3.0, 1.0, "PPO | DQN | rule | fixed", kind="edge", head="Policy")
exe = c.box(2.6, 4.15, 3.0, 1.0, "safety timing layer", kind="safety", head="PhaseExecutor")
out = c.box(2.6, 5.75, 3.0, 1.0, "simulated lights", kind="hw", head="SignalOutput")
c.arrow([(4.1, 1.95), (4.1, 2.55)], label="counts, queues", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)
c.arrow([(4.1, 3.55), (4.1, 4.15)], label="approach", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)
c.arrow([(4.1, 5.15), (4.1, 5.75)], label="lights G/Y/R", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)

# ---------------- left column: inputs and offline training
cam = c.box(0.1, 0.4, 2.0, 0.9, "4 cameras or\nrecorded clips", kind="ext")
sumo = c.box(0.1, 1.5, 2.0, 0.95, "SUMO world\n(closed loop)", kind="percep")
model = c.box(0.1, 2.65, 2.0, 0.8, "PPO / DQN\nmodel files", kind="train")
train = c.box(0.1, 4.2, 2.0, 1.75, "SUMO with\nPPO or DQN", kind="train", head="Offline training")
c.arrow([cam.at("r", 0.5), per.at("l", 0.3)])
c.arrow([sumo.at("r", 0.5), per.at("l", 0.8)], tail="filled")
c.arrow([model.at("r"), pol.at("l")])
c.arrow([train.at("t"), model.at("b")], label="saves", lpos=0.5, loff=(0.5, 0))

# ---------------- central server side
srv = c.box(7.3, 1.2, 2.55, 2.15, "FastAPI\nREST + WebSocket\nauth, SQLite log", kind="server", head="Central server")
dash = c.box(7.3, 5.0, 2.55, 1.2, "React dashboard\n(browser)", kind="ui")
opr = c.box(7.3, 7.5, 2.55, 0.9, "Viewer, operator,\nadministrator", kind="ext")
c.arrow([(5.8, 1.75), (7.3, 1.75)], label="POST\n/edge/report\n(1 Hz)", lpos=0.5, loff=(0, -0.62), lbg=None)
c.arrow([(7.3, 2.85), (5.8, 2.85)], label="command in\nreply", lpos=0.5, loff=(0, 0.45), lbg=None, dashed=True)
c.arrow([(8.0, 3.35), (8.0, 5.0)], label="WebSocket\n/ws/live\n1 Hz", lpos=0.5, loff=(-0.05, 0), lha="right", lbg=None)
c.arrow([(9.3, 5.0), (9.3, 3.35)], label="commands,\nlanes", lpos=0.5, loff=(-0.05, 0.0), lha="right", lbg=None)
c.arrow([(8.55, 6.2), (8.55, 7.5)], tail="filled")

# ---------------- independence note
note = c.box(0.1, 7.55, 5.7, 1.45, "If the server is down, the edge keeps deciding\nand driving the lights. It retries every 5 s.",
             kind="train", head="Edge independence", dashed=True, fill="#FFF8DC")

c.save(os.path.join(HERE, "..", "fig_architecture_conceptual.png"))
