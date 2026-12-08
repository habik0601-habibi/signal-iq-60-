"""
signal_iq/sumo/build_network.py
---------------------------------
Generate the SUMO network for a four-way signalised intersection.

Each approach (N, E, S, W) has two inbound and two outbound lanes, 300 m long,
50 km/h, left-hand traffic as in Pakistan.  Lane-area (E2) detectors cover the last ``DETECTION_ZONE_M`` metres
before each stop line: that zone plays the role of the camera's field of view,
so the agent reads the same "vehicles in view" and "stopped vehicles" that
YOLO will give it on real footage.

    python -m signal_iq.sumo.build_network
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import sumolib

from signal_iq.config import DETECTION_ZONE_M

NET_DIR = Path(__file__).resolve().parent / "network"
NET_FILE = NET_DIR / "intersection.net.xml"
DET_FILE = NET_DIR / "detectors.add.xml"
TLS_ID = "C"
APPROACH_EDGES = ["n_in", "e_in", "s_in", "w_in"]     # index = approach (lane_0..lane_3)

ARM_LENGTH = 300.0
SPEED = 13.89
LANES = 2


def _write_plain_xml() -> tuple[Path, Path]:
    nodes = {"C": (0, 0), "N": (0, ARM_LENGTH), "E": (ARM_LENGTH, 0), "S": (0, -ARM_LENGTH), "W": (-ARM_LENGTH, 0)}
    nod = NET_DIR / "intersection.nod.xml"
    nod.write_text(
        "<nodes>\n"
        + "\n".join(
            f'  <node id="{k}" x="{x}" y="{y}" type="{"traffic_light" if k == "C" else "priority"}"/>'
            for k, (x, y) in nodes.items()
        )
        + "\n</nodes>\n"
    )
    edges = []
    for arm, name in zip("NESW", "nesw"):
        edges.append(f'  <edge id="{name}_in" from="{arm}" to="C" numLanes="{LANES}" speed="{SPEED}"/>')
        edges.append(f'  <edge id="{name}_out" from="C" to="{arm}" numLanes="{LANES}" speed="{SPEED}"/>')
    edg = NET_DIR / "intersection.edg.xml"
    edg.write_text("<edges>\n" + "\n".join(edges) + "\n</edges>\n")
    return nod, edg


def _write_detectors() -> None:
    net = sumolib.net.readNet(str(NET_FILE))
    rows = []
    for edge_id in APPROACH_EDGES:
        for lane in net.getEdge(edge_id).getLanes():
            length = lane.getLength()
            start = max(0.0, length - DETECTION_ZONE_M)
            rows.append(
                f'  <laneAreaDetector id="det_{lane.getID()}" lane="{lane.getID()}" '
                f'pos="{start:.2f}" endPos="{length:.2f}" period="3600" file="{os.devnull}"/>'
            )
    DET_FILE.write_text("<additional>\n" + "\n".join(rows) + "\n</additional>\n")


def build() -> Path:
    NET_DIR.mkdir(parents=True, exist_ok=True)
    nod, edg = _write_plain_xml()
    subprocess.run(
        [
            sumolib.checkBinary("netconvert"),
            "--node-files", str(nod),
            "--edge-files", str(edg),
            "--output-file", str(NET_FILE),
            "--tls.default-type", "static",
            "--no-turnarounds", "true",
            "--lefthand", "true",          # Pakistan drives on the left
            "--no-warnings", "true",
        ],
        check=True,
    )
    _write_detectors()
    return NET_FILE


def ensure_network() -> Path:
    if not (NET_FILE.is_file() and DET_FILE.is_file()):
        build()
    return NET_FILE


if __name__ == "__main__":
    print("Built", build())
