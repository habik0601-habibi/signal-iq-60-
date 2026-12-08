"""
signal_iq/edge/edge_runner.py
-------------------------------
The program that runs on the intersection's edge computer.

Every second:  perceive (YOLO or SUMO) -> every 5 s ask the policy which
approach should be green -> PhaseExecutor makes it safe -> SignalOutput shows
it (dashboard or Arduino) -> report to the central server, which may answer
with an operator command (force a phase, all-red, emergency priority, resume AI).

An emergency vehicle seen on one approach for 3 consecutive seconds gets
priority green locally, without waiting for the server; it ends once the
vehicle has cleared (or after EMERGENCY_GREEN_DURATION) and the AI resumes.
Priority order: operator all-red hold > emergency vehicle > operator force > AI.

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
    EMERGENCY_CLASS,
    EMERGENCY_CLEAR_AFTER,
    EMERGENCY_CONFIDENCE_THRESHOLD,
    EMERGENCY_GREEN_DURATION,
    EMERGENCY_MIN_GREEN,
    INTERSECTION_ID,
    LOG_FORMAT,
    RL_DECISION_INTERVAL,
    RL_DQN_PATH,
    RL_MODEL_PATH,
    RL_NUM_LANES,
    SERVER_URL,
    YOLO_MODEL_PATH,
)
from signal_iq.controller.emergency_override import EmergencyOverride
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
        self.control = "ai"           # ai | override | all_red | emergency
        self.override_lane: Optional[int] = None
        self.override_until = 0.0
        # Emergency priority: confirmed over EMERGENCY_CONSECUTIVE_FRAMES observations (one per second)
        self.ev_confirm = EmergencyOverride()
        self.emergency: Optional[dict] = None
        self.last_emergency: Optional[dict] = None
        self.lane_regions_version = 0
        self._ev_waiting_logged = False
        # Events for the central server's log; kept until a report gets through
        self.pending_events: list[dict] = []
        self._cameras: Optional[list[bool]] = None

    # ------------------------------------------------------------------

    def _event(self, kind: str, lane: Optional[int] = None, detail: str = "") -> None:
        self.pending_events.append({"ts": time.time(), "kind": kind,
                                    "lane": None if lane is None else f"lane_{lane}", "detail": detail})
        del self.pending_events[:-200]

    def apply_config(self, reply: Optional[dict]) -> None:
        """Configuration carried by the server's reply: lane regions drawn on the dashboard (M-03)."""
        if not reply or "lane_regions" not in reply:
            return
        version = int(reply.get("lane_regions_version") or 0)
        if version != self.lane_regions_version:
            self.lane_regions_version = version
            self.perception.set_lane_regions(reply["lane_regions"] or {})
            logger.info("Lane regions updated (version %d).", version)

    def _apply_command(self, cmd: Optional[dict]) -> None:
        if cmd and cmd.get("id") != self.command_id:
            self.command_id = cmd.get("id")
            kind = cmd.get("type")
            if kind == "force":
                if self.emergency:
                    self._end_emergency("operator override")
                self.control = "override"
                self.override_lane = int(cmd["lane"])
                self.override_until = time.time() + float(cmd.get("duration", 30))
                self.executor.preempt(self.override_lane)
                logger.warning("Operator override: approach %d green for %ss", self.override_lane, cmd.get("duration"))
            elif kind == "all_red":
                if self.emergency:
                    self._end_emergency("all-red hold")
                self.control = "all_red"
                self.executor.hold_all_red()
                logger.warning("Operator: ALL-RED hold")
            elif kind == "emergency":
                self._start_emergency(int(cmd["lane"]), "operator", float(cmd.get("duration", EMERGENCY_GREEN_DURATION)))
            elif kind == "spawn_emergency":
                lane = int(cmd["lane"])
                if self.perception.spawn_emergency(lane):
                    self._event("emergency_vehicle_sent", lane, "simulated ambulance entering the junction")
            elif kind == "emergency_clear":
                if self.emergency:
                    self._end_emergency("cleared by operator")
                    self._resume_ai()
            elif kind == "auto":
                if self.emergency:
                    self._end_emergency("operator resumed AI")
                self._resume_ai()
        if self.control == "override" and time.time() >= self.override_until:
            self._resume_ai()

    def _resume_ai(self) -> None:
        if self.control != "ai":
            logger.info("Resuming autonomous control.")
        self.control = "ai"
        self.override_lane = None
        self.executor.release()

    # ------------------------------------------------------------------
    # Emergency vehicle priority (M-15 / M-16 / FR-19 / FR-21)
    # ------------------------------------------------------------------

    def _start_emergency(self, lane: int, source: str, max_s: float) -> None:
        self.control = "emergency"
        self.override_lane = None
        self.emergency = {"lane": lane, "source": source, "started": self.t, "last_seen": self.t,
                          "max_until": self.t + max_s, "started_at": time.time()}
        self.executor.preempt(lane)
        self._event("emergency_start", lane, f"source={source}")
        logger.warning("EMERGENCY priority: approach %d green (%s)", lane, source)

    def _end_emergency(self, reason: str) -> None:
        em = self.emergency
        self.emergency = None
        self.ev_confirm.reset()
        held = self.t - em["started"]
        self.last_emergency = {"lane": em["lane"], "source": em["source"], "held_s": held,
                               "ended_at": time.time(), "reason": reason}
        self._event("emergency_end", em["lane"], f"{reason}; green held {held} s")
        logger.info("Emergency priority ended on approach %d (%s).", em["lane"], reason)

    def _update_emergency(self) -> None:
        conf = self.perception.emergencies()
        seen = [c >= EMERGENCY_CONFIDENCE_THRESHOLD for c in conf]
        em = self.emergency
        if em is None:
            if self.control == "all_red":
                if any(seen) and not self._ev_waiting_logged:
                    lane = seen.index(True)
                    self._event("emergency_waiting", lane, "emergency vehicle seen during operator all-red hold")
                    self._ev_waiting_logged = True
                return
            self._ev_waiting_logged = False
            triggered = self.ev_confirm.update(
                {f"lane_{i}": [{"class_name": EMERGENCY_CLASS, "confidence": c}] if seen[i] else []
                 for i, c in enumerate(conf)})
            if triggered:
                self._start_emergency(int(triggered.split("_")[1]), "detector", EMERGENCY_GREEN_DURATION)
            return
        if seen[em["lane"]]:
            em["last_seen"] = self.t
        held = self.t - em["started"]
        if self.t >= em["max_until"]:
            self._end_emergency("maximum emergency green reached")
            self._resume_ai()
        elif (em["source"] == "detector" and held >= EMERGENCY_MIN_GREEN
              and self.t - em["last_seen"] >= EMERGENCY_CLEAR_AFTER):
            self._end_emergency("vehicle cleared the junction")
            self._resume_ai()

    def _check_cameras(self) -> None:
        status = self.perception.camera_status()
        if status is not None and self._cameras is not None:
            for i, (was, now) in enumerate(zip(self._cameras, status)):
                if was and not now:
                    self._event("camera_lost", i, "no frames; using last good measurement")
                elif now and not was:
                    self._event("camera_restored", i)
        self._cameras = status

    def step(self, cmd: Optional[dict]) -> dict:
        counts, queues = self.perception.observe()
        self._check_cameras()
        self._apply_command(cmd)
        self._update_emergency()
        ex = self.executor

        if self.control == "emergency" and self.emergency:
            ex.request(self.emergency["lane"])
        elif self.control == "override" and self.override_lane is not None:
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
        """Signal state for the dashboard; during an override or emergency the countdown is its time left."""
        state = self.executor.signal_state()
        if self.control == "override" and self.override_lane is not None:
            lane = state[f"lane_{self.override_lane}"]
            if lane["signal"] == "GREEN":
                lane["remaining"] = round(max(0.0, min(lane["remaining"], self.override_until - time.time())), 1)
        elif self.control == "emergency" and self.emergency:
            lane = state[f"lane_{self.emergency['lane']}"]
            if lane["signal"] == "GREEN":
                lane["remaining"] = float(max(0, self.emergency["max_until"] - self.t))
        return state

    def _emergency_report(self) -> Optional[dict]:
        em = self.emergency
        if em is None:
            return None
        return {"lane": f"lane_{em['lane']}", "approach": em["lane"], "source": em["source"],
                "held_s": self.t - em["started"], "max_s": em["max_until"] - em["started"],
                "started_at": em["started_at"]}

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
        breakdown = self.perception.lane_breakdown()
        if breakdown:
            for i, per_lane in enumerate(breakdown[:RL_NUM_LANES]):
                if per_lane:
                    lanes[f"lane_{i}"]["lanes"] = per_lane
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
            "emergency": self._emergency_report(),
            "last_emergency": self.last_emergency,
            "cameras": self._cameras,
            "model": self.policy.info() if hasattr(self.policy, "info") else None,
            "events": list(self.pending_events),
            "scene": self.perception.scene(),
            "lane_regions_version": self.lane_regions_version,
        }

    def run(self, speed: float = 1.0) -> None:
        cmd = None
        next_tick = time.monotonic()
        try:
            while True:
                report = self.step(cmd)
                cmd = self.client.report(report) if self.client else None
                if self.client is not None and self.client.online:
                    self.apply_config(getattr(self.client, "last_reply", None))
                if self.client is None or self.client.online:
                    sent = len(report["events"])
                    del self.pending_events[:sent]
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


def make_policy(name: str, model_path: Optional[str]):
    if name == "rl":
        return RLPolicy(model_path or RL_MODEL_PATH)
    if name == "rl_dqn":
        return RLPolicy(model_path or RL_DQN_PATH, algo="dqn")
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
    ap.add_argument("--profiles", default=None, metavar="JSON",
                    help="demand profile file for --sumo, e.g. signal_iq/data/islamabad_profiles.json")
    ap.add_argument("--no-tracking", action="store_true",
                    help="video: plain per-frame detection instead of ByteTrack tracking")
    ap.add_argument("--emergency-every", type=int, default=0, metavar="S",
                    help="SUMO only: send an ambulance through every S seconds to show emergency priority")
    ap.add_argument("--policy", choices=["rl", "rl_dqn", "rule", "fixed"], default="rl",
                    help="rl = PPO agent, rl_dqn = DQN agent, rule = rule-based, fixed = fixed-time")
    ap.add_argument("--model", default=None, help="RL model file (default: the PPO or DQN model in models/)")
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
        perception: Perception = SumoPerception(args.sumo, executor, gui=args.gui,
                                                emergency_every=args.emergency_every,
                                                profiles_path=args.profiles)
        hour = args.hour if args.hour is not None else perception.profile.sample_hour(np.random.default_rng())
    else:
        perception = VideoPerception(args.video, args.yolo, tracking=not args.no_tracking)
        hour = args.hour
        if args.speed != 1.0:
            ap.error("--speed only applies to --sumo; video plays in real time")
        if args.emergency_every:
            ap.error("--emergency-every only applies to --sumo; on video, emergency priority needs a detector "
                     "trained with an emergency class, or the dashboard's emergency button")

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
