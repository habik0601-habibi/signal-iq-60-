"""
signal_iq/edge/edge_runner.py
-------------------------------
The program that runs on the intersection's edge computer.

Every second:  perceive (YOLO or SUMO) -> every 5 s ask the policy which
approach should be green -> PhaseExecutor makes it safe -> SignalOutput shows
it (dashboard or Arduino) -> report to the central server, which may answer
with an operator command (force a phase, all-red, resume AI).

Examples::

    # 60 %: shadow mode on footage (N E S W order), lights shown on the dashboard
    python -m signal_iq.edge.edge_runner --video n.mp4 e.mp4 s.mp4 w.mp4

    # 60 %: closed loop in SUMO, watch it in sumo-gui
    python -m signal_iq.edge.edge_runner --sumo morning_rush --gui

    # Final: real LEDs through the Arduino
    python -m signal_iq.edge.edge_runner --video 0 1 2 3 --output arduino --port COM5
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import time
from typing import Optional

import numpy as np

from signal_iq.config import (
    INTERSECTION_ID,
    LOG_FORMAT,
    RL_DECISION_INTERVAL,
    RL_MODEL_PATH,
    RL_NUM_LANES,
    SERVER_URL,
    YOLO_MODEL_PATH,
)
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.edge.perception import Perception, SumoPerception, VideoPerception
from signal_iq.edge.server_client import ServerClient
from signal_iq.outputs.signal_output import SignalOutput, SimulatedOutput
from signal_iq.rl.baselines import ActuatedPolicy, FixedTimePolicy
from signal_iq.rl.observation import Snapshot
from signal_iq.rl.rl_controller import RLPolicy

logger = logging.getLogger("signal_iq.edge")


class Clock:
    """Local time of day; can start at a chosen hour for demos (e.g. 8.0 = morning rush)."""

    def __init__(self, start_hour: Optional[float]) -> None:
        self.start_hour = start_hour
        self.t0 = time.monotonic()

    def hour(self) -> float:
        if self.start_hour is None:
            now = dt.datetime.now()
            return now.hour + now.minute / 60.0
        return (self.start_hour + (time.monotonic() - self.t0) / 3600.0) % 24.0


class EdgeController:
    def __init__(self, perception: Perception, policy, output: SignalOutput, executor: PhaseExecutor,
                 client: Optional[ServerClient], clock: Clock, intersection_id: str) -> None:
        self.perception = perception
        self.policy = policy
        self.output = output
        self.executor = executor
        self.client = client
        self.clock = clock
        self.intersection_id = intersection_id
        self.t = 0
        self.decision: Optional[dict] = None
        self.decisions = 0
        self.command_id: Optional[int] = None
        self.control = "ai"           # ai | override | all_red
        self.override_lane: Optional[int] = None
        self.override_until = 0.0

    # ------------------------------------------------------------------

    def _apply_command(self, cmd: Optional[dict]) -> None:
        if cmd and cmd.get("id") != self.command_id:
            self.command_id = cmd.get("id")
            kind = cmd.get("type")
            if kind == "force":
                self.control = "override"
                self.override_lane = int(cmd["lane"])
                self.override_until = time.time() + float(cmd.get("duration", 30))
                self.executor.preempt(self.override_lane)
                logger.warning("Operator override: approach %d green for %ss", self.override_lane, cmd.get("duration"))
            elif kind == "all_red":
                self.control = "all_red"
                self.executor.hold_all_red()
                logger.warning("Operator: ALL-RED hold")
            elif kind == "auto":
                self._resume_ai()
        if self.control == "override" and time.time() >= self.override_until:
            self._resume_ai()

    def _resume_ai(self) -> None:
        if self.control != "ai":
            logger.info("Resuming autonomous control.")
        self.control = "ai"
        self.override_lane = None
        self.executor.release()

    def step(self, cmd: Optional[dict]) -> dict:
        counts, queues = self.perception.observe()
        self._apply_command(cmd)
        ex = self.executor

        if self.control == "override" and self.override_lane is not None:
            ex.request(self.override_lane)
        elif self.control == "ai" and self.t % RL_DECISION_INTERVAL == 0:
            snap = Snapshot(counts=counts, queues=queues, green_approach=ex.holder,
                            in_clearance=ex.in_clearance, green_elapsed=ex.green_elapsed,
                            since_green=list(ex.since_green), hour=self.clock.hour())
            choice = self.policy.select(snap)
            ex.request(choice)
            self.decisions += 1
            self.decision = {
                "approach": choice,
                "lane": f"lane_{choice}",
                "keep": choice == ex.holder,
                "at": time.time(),
                "counts": counts,
                "queues": queues,
            }

        ex.tick(1.0, queues)
        lights = ex.lights()
        self.output.apply(lights)
        self.perception.advance(lights)
        self.t += 1
        return self._report(counts, queues)

    def _signal_state(self) -> dict:
        """Signal state for the dashboard; during an operator override the countdown is the override time left."""
        state = self.executor.signal_state()
        if self.control == "override" and self.override_lane is not None:
            lane = state[f"lane_{self.override_lane}"]
            if lane["signal"] == "GREEN":
                lane["remaining"] = round(max(0.0, min(lane["remaining"], self.override_until - time.time())), 1)
        return state

    def _report(self, counts: list[float], queues: list[float]) -> dict:
        ex = self.executor
        truth = self.perception.lane_metrics()
        lanes = {}
        for i in range(RL_NUM_LANES):
            lane = {"count": counts[i], "queue": queues[i]}
            if truth:
                lane.update(avg_wait=round(truth[i]["avg_wait"], 1), passed=truth[i]["passed"])
            else:
                # Camera-only estimate: how long a stopped queue has been facing red.
                lane.update(avg_wait=round(ex.since_green[i], 1) if queues[i] > 0 else 0.0, passed=None)
            lanes[f"lane_{i}"] = lane
        return {
            "intersection_id": self.intersection_id,
            "ts": time.time(),
            "mode": "live" if self.output.name == "arduino" else self.perception.mode,
            "perception": self.perception.source,
            "output": self.output.name,
            "policy": getattr(self.policy, "name", type(self.policy).__name__),
            "control": self.control,
            "phase": ex.phase.value,
            "green_lane": f"lane_{ex.holder}",
            "signal_state": self._signal_state(),
            "lanes": lanes,
            "decision": self.decision,
            "decisions": self.decisions,
            "hour": round(self.clock.hour(), 2),
            "hardware": self.output.read_back(),
            "frames": self.perception.frames(),
        }

    def run(self, speed: float = 1.0) -> None:
        cmd = None
        next_tick = time.monotonic()
        try:
            while True:
                report = self.step(cmd)
                cmd = self.client.report(report) if self.client else None
                if self.t % 10 == 0:
                    queues = [int(report["lanes"][f"lane_{i}"]["queue"]) for i in range(RL_NUM_LANES)]
                    logger.info("t=%ds lights=%s queues=%s policy=%s control=%s server=%s",
                                self.t, "".join(self.executor.lights()), queues, report["policy"],
                                self.control, "up" if self.client and self.client.online else "down")
                next_tick += 1.0 / speed
                time.sleep(max(0.0, next_tick - time.monotonic()))
        except KeyboardInterrupt:
            logger.info("Stopping edge controller.")
        finally:
            self.output.close()
            self.perception.close()


def make_policy(name: str, model_path: str):
    if name == "rl":
        return RLPolicy(model_path)
    if name == "rule":
        return ActuatedPolicy()
    return FixedTimePolicy()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--video", nargs=4, metavar=("N", "E", "S", "W"),
                     help="four sources: files, camera indices or RTSP URLs")
    src.add_argument("--sumo", metavar="PROFILE", help="closed-loop SUMO world: morning_rush, midday, evening_rush, night")
    ap.add_argument("--gui", action="store_true", help="show sumo-gui (with --sumo)")
    ap.add_argument("--policy", choices=["rl", "rule", "fixed"], default="rl")
    ap.add_argument("--model", default=RL_MODEL_PATH)
    ap.add_argument("--yolo", default=YOLO_MODEL_PATH)
    ap.add_argument("--output", choices=["sim", "arduino"], default="sim")
    ap.add_argument("--port", default="auto", help="Arduino serial port, e.g. COM5")
    ap.add_argument("--server", default=SERVER_URL)
    ap.add_argument("--no-server", action="store_true", help="run fully standalone")
    ap.add_argument("--id", default=INTERSECTION_ID)
    ap.add_argument("--hour", type=float, default=None, help="pretend the clock starts at this hour")
    ap.add_argument("--speed", type=float, default=1.0, help="ticks per real second (SUMO only)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

    executor = PhaseExecutor()
    if args.sumo:
        perception: Perception = SumoPerception(args.sumo, executor, gui=args.gui)
        hour = args.hour if args.hour is not None else perception.profile.sample_hour(np.random.default_rng())
    else:
        perception = VideoPerception(args.video, args.yolo)
        hour = args.hour
        if args.speed != 1.0:
            ap.error("--speed only applies to --sumo; video plays in real time")

    if args.output == "arduino":
        from signal_iq.outputs.arduino_output import ArduinoOutput
        output: SignalOutput = ArduinoOutput(args.port)
    else:
        output = SimulatedOutput()

    policy = make_policy(args.policy, args.model)
    logger.info("Edge %s | perception=%s | policy=%s | output=%s", args.id, perception.source,
                getattr(policy, "name", args.policy), output.name)
    client = None if args.no_server else ServerClient(args.server)
    EdgeController(perception, policy, output, executor, client, Clock(hour), args.id).run(args.speed)


if __name__ == "__main__":
    main()
