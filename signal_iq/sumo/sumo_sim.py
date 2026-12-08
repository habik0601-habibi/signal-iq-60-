"""
signal_iq/sumo/sumo_sim.py
----------------------------
SUMO-backed intersection used for training, evaluation and the live demo.

The policy never talks to SUMO directly.  Each second the caller passes the
lights chosen by :class:`PhaseExecutor`; this class writes them to the traffic
light, advances SUMO one step, and exposes:

* ``counts()`` / ``queues()`` - vehicles and stopped vehicles inside each
  approach's detection zone (what a camera + YOLO can see),
* ``reward_queues()`` - ground-truth halting vehicles on the whole approach,
* ``summary()`` - per-vehicle waiting statistics from SUMO's tripinfo output.

Demand comes from a :class:`DemandProfile`: Poisson flows per approach with
turning ratios, split into 5-minute slices whose rates drift randomly so the
agent cannot memorise a fixed pattern.  The vehicle mix includes motorcycles,
buses and trucks.
"""

from __future__ import annotations

import itertools
import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

from signal_iq.config import RL_NUM_LANES, SUMO_WARMUP_S

SCENE_RADIUS_M = 150.0      # vehicles sent to the dashboard's bird's-eye view (metres from the junction centre)
from signal_iq.rl.demand import DemandProfile
from signal_iq.sumo.build_network import APPROACH_EDGES, DET_FILE, TLS_ID, ensure_network

OUT_EDGES = ["n_out", "e_out", "s_out", "w_out"]
TURN_RATIOS = {"straight": 0.6, "right": 0.2, "left": 0.2}
SLICE_S = 300
_ids = itertools.count()

DEFAULT_MIX = {"car": 0.65, "moto": 0.22, "bus": 0.05, "truck": 0.08}
_VTYPE_ATTRS = {
    "car": 'vClass="passenger" length="4.5"',
    "moto": 'vClass="motorcycle" length="2.2" maxSpeed="16"',
    "bus": 'vClass="bus" length="11"',
    "truck": 'vClass="truck" length="9"',
}


def vtypes_xml(mix: dict[str, float] | None = None) -> str:
    """The ``mix`` vehicle distribution; ``mix`` overrides the default shares (keys car/moto/bus/truck)."""
    mix = mix or DEFAULT_MIX
    unknown = set(mix) - set(_VTYPE_ATTRS)
    if unknown:
        raise ValueError(f"Unknown vehicle types in mix: {sorted(unknown)}")
    rows = [f'    <vType id="{k}" {_VTYPE_ATTRS[k]} probability="{v:g}"/>' for k, v in mix.items() if v > 0]
    return "\n".join(['  <vTypeDistribution id="mix">', *rows, "  </vTypeDistribution>"])


VTYPES = vtypes_xml()
# Only written when emergency vehicles are enabled, so training/evaluation route files are unchanged.
EMERGENCY_VTYPE = ('  <vType id="emergency" vClass="emergency" length="6" color="1,0,0" '
                   'guiShape="emergency" speedFactor="1.3"/>')


def _destinations(i: int) -> dict[str, int]:
    # Approaches are ordered clockwise N, E, S, W.  Traffic from N heading straight leaves via S.
    return {"straight": (i + 2) % 4, "left": (i + 1) % 4, "right": (i + 3) % 4}


def _traci(gui: bool):
    if gui:
        import traci
        return traci
    import libsumo
    return libsumo


class SumoSim:
    def __init__(
        self,
        profile: DemandProfile,
        rng: np.random.Generator,
        duration: int,
        gui: bool = False,
        collect_metrics: bool = True,
        intensity_jitter: float = 0.2,
        emergency_every: int = 0,
        allow_emergency: bool = False,
    ) -> None:
        self.profile = profile
        self.emergency_every = emergency_every     # seconds between injected emergency vehicles (0 = none)
        self.allow_emergency = allow_emergency or emergency_every > 0   # ambulances can be sent in on request
        self._short_ids: dict[str, int] = {}
        self._next_sid = 0
        self._ev_count = 0
        self.rng = rng
        self.duration = duration
        self.gui = gui
        self.collect_metrics = collect_metrics
        self.intensity_jitter = intensity_jitter
        self.t = 0
        self._tmp = Path(tempfile.gettempdir()) / "signal_iq_sumo"
        self._tmp.mkdir(exist_ok=True)
        tag = f"{os.getpid()}_{next(_ids)}"
        self._route_file = self._tmp / f"routes_{tag}.rou.xml"
        self._trip_file = self._tmp / f"tripinfo_{tag}.xml"
        self._sumo = _traci(gui)
        self._lane_ids: list[list[str]] = []
        self._link_approach: list[int] = []
        self._max_halting = 0
        self._on_edge: list[set] = [set() for _ in APPROACH_EDGES]
        self._passed = [0] * len(APPROACH_EDGES)
        self._arrived = 0
        self._running = False

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _write_routes(self) -> None:
        total = SUMO_WARMUP_S + self.duration
        scale = self.rng.uniform(1 - self.intensity_jitter, 1 + self.intensity_jitter, RL_NUM_LANES)
        drift = np.ones(RL_NUM_LANES)
        lines = ["<routes>", vtypes_xml(getattr(self.profile, "vehicle_mix", None))]
        if self.allow_emergency:
            lines.append(EMERGENCY_VTYPE)
        flows = []
        for k, begin in enumerate(range(0, total, SLICE_S)):
            end = min(begin + SLICE_S, total)
            drift = np.clip(drift * np.exp(self.rng.normal(0, 0.12, RL_NUM_LANES)), 0.6, 1.6)
            for i in range(RL_NUM_LANES):
                rate = self.profile.rates[i] * scale[i] * drift[i]
                for turn, dest in _destinations(i).items():
                    r = rate * TURN_RATIOS[turn]
                    if r <= 0:
                        continue
                    flows.append(
                        (begin, f'  <flow id="f{k}_{i}_{turn}" type="mix" begin="{begin}" end="{end}" '
                                f'from="{APPROACH_EDGES[i]}" to="{OUT_EDGES[dest]}" period="exp({r:.5f})" '
                                f'departLane="best" departSpeed="max"/>')
                    )
        lines += [f for _, f in sorted(flows, key=lambda x: x[0])]
        lines.append("</routes>")
        self._route_file.write_text("\n".join(lines))

    def start(self) -> None:
        net = ensure_network()
        self._write_routes()
        binary = "sumo-gui" if self.gui else "sumo"
        cmd = [
            binary,
            "-n", str(net),
            "-a", str(DET_FILE),
            "-r", str(self._route_file),
            "--step-length", "1",
            "--seed", str(int(self.rng.integers(0, 2**31 - 1))),
            "--no-step-log", "true",
            "--no-warnings", "true",
            "--time-to-teleport", "-1",
            "--waiting-time-memory", "10000",
        ]
        if self.collect_metrics:
            cmd += ["--tripinfo-output", str(self._trip_file), "--tripinfo-output.write-unfinished", "true"]
        if self.gui:
            cmd += ["--start"]
            from sumolib import checkBinary
            cmd[0] = checkBinary("sumo-gui")
        self._sumo.start(cmd)
        self._running = True

        tl = self._sumo.trafficlight
        links = tl.getControlledLinks(TLS_ID)
        self._link_approach = [APPROACH_EDGES.index(link[0][0].rsplit("_", 1)[0]) for link in links]
        self._lane_ids = [
            [d for d in self._sumo.lanearea.getIDList() if d.startswith(f"det_{e}_")] for e in APPROACH_EDGES
        ]
        self._centre = self._sumo.junction.getPosition(TLS_ID)    # netconvert shifts the network coordinates

    def warmup(self, executor) -> None:
        """Run unrecorded seconds under the executor's default rotation so the junction is not empty."""
        for _ in range(SUMO_WARMUP_S):
            executor.tick(1.0, self.reward_queues())
            self._advance(executor.lights())
        self.t = 0

    # ------------------------------------------------------------------
    # Stepping
    # ------------------------------------------------------------------

    def _advance(self, lights: tuple[str, ...]) -> None:
        colour = {"G": "G", "Y": "y", "R": "r"}
        state = "".join(colour[lights[a]] for a in self._link_approach)
        self._sumo.trafficlight.setRedYellowGreenState(TLS_ID, state)
        self._sumo.simulationStep()

    def step(self, lights: tuple[str, ...]) -> None:
        if self.emergency_every and self.t % self.emergency_every == self.emergency_every // 2:
            self._add_emergency_vehicle()
        self._advance(lights)
        self.t += 1
        self._arrived += self._sumo.simulation.getArrivedNumber()
        self._max_halting = max(self._max_halting, max(self.reward_queues()))

    # ------------------------------------------------------------------
    # Read-out
    # ------------------------------------------------------------------

    def counts(self) -> list[float]:
        la = self._sumo.lanearea
        return [float(sum(la.getLastStepVehicleNumber(d) for d in dets)) for dets in self._lane_ids]

    def queues(self) -> list[float]:
        la = self._sumo.lanearea
        return [float(sum(la.getLastStepHaltingNumber(d) for d in dets)) for dets in self._lane_ids]

    def _add_emergency_vehicle(self) -> None:
        """Send one ambulance in from a random approach, straight through the junction."""
        self.add_emergency_vehicle(int(self.rng.integers(0, RL_NUM_LANES)))

    def add_emergency_vehicle(self, i: int) -> str:
        """Send one ambulance in on approach *i* (0-3), straight through the junction; returns its id."""
        if not self.allow_emergency:
            raise RuntimeError("SumoSim was started without allow_emergency")
        self._ev_count += 1
        rid, vid = f"ev_route_{self._ev_count}", f"ambulance_{self._ev_count}"
        self._sumo.route.add(rid, [APPROACH_EDGES[i], OUT_EDGES[_destinations(i)["straight"]]])
        self._sumo.vehicle.add(vid, rid, typeID="emergency", departLane="best", departSpeed="max")
        return vid

    def emergency_in_zone(self) -> list[bool]:
        """Whether an emergency vehicle is inside each approach's camera zone."""
        if not self.allow_emergency:
            return [False] * len(self._lane_ids)
        la, veh = self._sumo.lanearea, self._sumo.vehicle
        return [any(veh.getTypeID(v) == "emergency" for d in dets for v in la.getLastStepVehicleIDs(d))
                for dets in self._lane_ids]

    def vehicles(self, radius: float = SCENE_RADIUS_M) -> list[list]:
        """
        Vehicles near the junction for the bird's-eye view: ``[id, x, y, angle, type, stopped]``.
        x/y are metres from the junction centre (north = +y), angle is SUMO's heading in degrees
        (0 = north, clockwise), type is car/moto/bus/truck/emergency, ids are small stable integers.
        """
        veh = self._sumo.vehicle
        for gone in self._sumo.simulation.getArrivedIDList():
            self._short_ids.pop(gone, None)
        out = []
        for vid in veh.getIDList():
            x, y = veh.getPosition(vid)
            x, y = x - self._centre[0], y - self._centre[1]
            if abs(x) > radius or abs(y) > radius:
                continue
            sid = self._short_ids.get(vid)
            if sid is None:
                sid = self._short_ids[vid] = self._next_sid
                self._next_sid += 1
            out.append([sid, round(x, 1), round(y, 1), round(veh.getAngle(vid)), veh.getTypeID(vid),
                        int(veh.getSpeed(vid) < 0.1)])
        return out

    def reward_queues(self) -> list[float]:
        e = self._sumo.edge
        return [float(e.getLastStepHaltingNumber(edge)) for edge in APPROACH_EDGES]

    def approach_metrics(self) -> list[dict]:
        """Ground truth for the dashboard: average current wait and vehicles served per approach."""
        out = []
        for i, edge in enumerate(APPROACH_EDGES):
            ids = set(self._sumo.edge.getLastStepVehicleIDs(edge))
            self._passed[i] += len(self._on_edge[i] - ids)
            self._on_edge[i] = ids
            n = len(ids)
            out.append({
                "avg_wait": self._sumo.edge.getWaitingTime(edge) / n if n else 0.0,
                "passed": self._passed[i],
                "halting": self._sumo.edge.getLastStepHaltingNumber(edge),
            })
        return out

    def close(self) -> None:
        if self._running:
            self._sumo.close()
            self._running = False

    def summary(self) -> dict:
        """Close SUMO (flushes tripinfo) and return waiting-time statistics for post-warmup vehicles."""
        self.close()
        waits: list[float] = []
        if self.collect_metrics and self._trip_file.is_file():
            for trip in ET.parse(self._trip_file).getroot().iter("tripinfo"):
                if float(trip.get("depart", "-1")) >= SUMO_WARMUP_S:
                    waits.append(float(trip.get("waitingTime", 0.0)))
            self._trip_file.unlink(missing_ok=True)
        self._route_file.unlink(missing_ok=True)
        hours = max(self.t, 1) / 3600.0
        return {
            "profile": self.profile.name,
            "avg_wait": float(np.mean(waits)) if waits else 0.0,
            "p95_wait": float(np.percentile(waits, 95)) if waits else 0.0,
            "max_wait": float(np.max(waits)) if waits else 0.0,
            "throughput_vph": self._arrived / hours,
            "max_queue": self._max_halting,
            "vehicles": len(waits),
        }

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

