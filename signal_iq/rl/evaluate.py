"""
signal_iq/rl/evaluate.py
--------------------------
Per-period comparison of fixed-time, rule-based and RL control.

Every controller faces the same demand realisations (same seeds) and the same
noisy observations.  Writes a markdown table and a JSON file to ``results/``.

    python -m signal_iq.rl.evaluate --episodes 20
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np

from signal_iq.config import RESULTS_DIR, RL_MODEL_PATH
from signal_iq.rl.baselines import ActuatedPolicy, FixedTimePolicy
from signal_iq.rl.demand import load_profiles
from signal_iq.rl.rl_controller import RLPolicy
from signal_iq.rl.traffic_env import TrafficSignalEnv

logger = logging.getLogger(__name__)

PERIOD_LABELS = {
    "morning_rush": "Morning rush",
    "midday": "Midday",
    "evening_rush": "Evening rush",
    "night": "Night",
}


def run_episode(env: TrafficSignalEnv, policy, seed: int, profile: str) -> dict:
    env.reset(seed=seed, options={"profile": profile})
    policy.reset()
    truncated = False
    info: dict = {}
    while not truncated:
        action = policy.select(env.last_snapshot)
        _, _, _, truncated, info = env.step(action)
    return info["summary"]


def evaluate(policies: dict, profiles: dict, episodes: int, base_seed: int = 10_000) -> dict:
    env = TrafficSignalEnv(profiles=profiles)
    results: dict = {}
    for pname in profiles:
        results[pname] = {}
        for cname, policy in policies.items():
            runs = [run_episode(env, policy, base_seed + k, pname) for k in range(episodes)]
            results[pname][cname] = {
                key: float(np.mean([r[key] for r in runs]))
                for key in ("avg_wait", "p95_wait", "max_wait", "throughput_vph", "max_queue", "vehicles")
            }
    return results


def to_markdown(results: dict, episodes: int) -> str:
    lines = [
        f"Average vehicle wait (seconds), mean of {episodes} seeded episodes per period.",
        "",
        "| Period | Fixed-time | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |",
        "|---|---|---|---|---|---|",
    ]
    for pname, row in results.items():
        f, r, p = (row[k]["avg_wait"] for k in ("fixed_time", "rule_based", "rl"))
        lines.append(
            f"| {PERIOD_LABELS.get(pname, pname)} | {f:.1f} | {r:.1f} | {p:.1f} "
            f"| {100 * (f - p) / max(f, 1e-9):+.0f}% | {100 * (r - p) / max(r, 1e-9):+0.0f}% |"
        )
    lines += ["", "95th-percentile wait (s) and throughput (veh/h):", "",
              "| Period | Fixed p95 | Rule p95 | RL p95 | Fixed veh/h | Rule veh/h | RL veh/h |",
              "|---|---|---|---|---|---|---|"]
    for pname, row in results.items():
        lines.append(
            f"| {PERIOD_LABELS.get(pname, pname)} "
            + " ".join(f"| {row[k]['p95_wait']:.0f}" for k in ("fixed_time", "rule_based", "rl"))
            + " "
            + " ".join(f"| {row[k]['throughput_vph']:.0f}" for k in ("fixed_time", "rule_based", "rl"))
            + " |"
        )
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--model", default=RL_MODEL_PATH)
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)

    rl = RLPolicy(args.model)
    if not rl.using_rl:
        raise SystemExit(f"No trained model at {args.model}. Run: python -m signal_iq.rl.train")
    policies = {"fixed_time": FixedTimePolicy(), "rule_based": ActuatedPolicy(), "rl": rl}
    results = evaluate(policies, load_profiles(), args.episodes)

    table = to_markdown(results, args.episodes)
    print(table)
    out = Path(RESULTS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    (out / f"evaluation_{stamp}.md").write_text(table + "\n")
    (out / f"evaluation_{stamp}.json").write_text(json.dumps(results, indent=2))
    (out / "evaluation_latest.md").write_text(table + "\n")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
