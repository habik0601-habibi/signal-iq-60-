"""
signal_iq/rl/evaluate.py
--------------------------
Per-period comparison of fixed-time, rule-based and RL control.

Every controller faces the same demand realisations (same seeds) and the same
noisy observations.  Writes a markdown table and a JSON file to ``results/``.

    python -m signal_iq.rl.evaluate --episodes 20
    python -m signal_iq.rl.evaluate --profiles data/islamabad_profiles.json --tag islamabad
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np

from signal_iq.config import RESULTS_DIR, RL_DQN_PATH, RL_MODEL_PATH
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
    "isb_peak": "Islamabad peak (est.)",
    "isb_daytime": "Islamabad daytime (est.)",
    "isb_light": "Islamabad light (est.)",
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


COLUMNS = {"fixed_time": "Fixed-time", "rule_based": "Rule-based", "rl": "RL (PPO)", "rl_dqn": "RL (DQN)"}


def to_markdown(results: dict, episodes: int) -> str:
    """Tables for whichever controllers were evaluated (fixed, rule-based, PPO and, if trained, DQN)."""
    keys = [k for k in COLUMNS if k in next(iter(results.values()))]
    agents = [k for k in keys if k.startswith("rl")]
    head = [COLUMNS[k] for k in keys] + [f"{COLUMNS[a]} vs {ref}" for a in agents for ref in ("fixed", "rule-based")]
    lines = [
        f"Average vehicle wait (seconds), mean of {episodes} seeded episodes per period. "
        "\"vs\" = reduction in average wait (positive = the agent waits less).",
        "",
        "| Period | " + " | ".join(head) + " |",
        "|---|" + "---|" * len(head),
    ]
    for pname, row in results.items():
        w = {k: row[k]["avg_wait"] for k in keys}
        cells = [f"{w[k]:.1f}" for k in keys]
        for a in agents:
            for ref in ("fixed_time", "rule_based"):
                cells.append(f"{100 * (w[ref] - w[a]) / max(w[ref], 1e-9):+.0f}%")
        lines.append(f"| {PERIOD_LABELS.get(pname, pname)} | " + " | ".join(cells) + " |")
    short = {"fixed_time": "Fixed", "rule_based": "Rule", "rl": "PPO", "rl_dqn": "DQN"}
    lines += ["", "95th-percentile wait (s) and throughput (veh/h):", "",
              "| Period | " + " | ".join(f"{short[k]} p95" for k in keys) + " | "
              + " | ".join(f"{short[k]} veh/h" for k in keys) + " |",
              "|---|" + "---|" * (2 * len(keys))]
    for pname, row in results.items():
        lines.append(f"| {PERIOD_LABELS.get(pname, pname)} | "
                     + " | ".join(f"{row[k]['p95_wait']:.0f}" for k in keys) + " | "
                     + " | ".join(f"{row[k]['throughput_vph']:.0f}" for k in keys) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--model", default=RL_MODEL_PATH, help="PPO model")
    ap.add_argument("--dqn-model", default=RL_DQN_PATH, help="DQN model (left out if the file does not exist)")
    ap.add_argument("--profiles", default=None, help="profile JSON to evaluate on (default: data/demand_profiles.json or built-ins)")
    ap.add_argument("--tag", default="", help="name suffix for the output files, e.g. islamabad")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)

    rl = RLPolicy(args.model)
    if not rl.using_rl:
        raise SystemExit(f"No trained model at {args.model}. Run: python -m signal_iq.rl.train")
    policies = {"fixed_time": FixedTimePolicy(), "rule_based": ActuatedPolicy(), "rl": rl}
    if Path(args.dqn_model).is_file():
        policies["rl_dqn"] = RLPolicy(args.dqn_model, algo="dqn")
    if args.profiles and not Path(args.profiles).is_file():
        raise SystemExit(f"No profile file at {args.profiles}")
    profiles = load_profiles(args.profiles) if args.profiles else load_profiles()
    results = evaluate(policies, profiles, args.episodes)

    table = to_markdown(results, args.episodes)
    print(table)
    out = Path(RESULTS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    tag = f"_{args.tag}" if args.tag else ""
    (out / f"evaluation{tag}_{stamp}.md").write_text(table + "\n")
    (out / f"evaluation{tag}_{stamp}.json").write_text(json.dumps(results, indent=2))
    (out / f"evaluation{tag}_latest.md").write_text(table + "\n")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
