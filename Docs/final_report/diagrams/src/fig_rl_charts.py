"""Charts for Chapter 4 (final report): validation curves of PPO and DQN, and average wait per period.

Data: signal_iq/runs/rl_ppo_lefthand.log and rl_dqn_train.log (validation lines),
signal_iq/results/evaluation_ppo_lefthand_20261208_181629.json (fixed, rule, new PPO) and
evaluation_20261208_181704.json (DQN). Run with the project venv:
    signal_iq/venv/Scripts/python.exe Docs/final_report/diagrams/src/fig_rl_charts.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
REPO = HERE.parents[3]
RES = REPO / "signal_iq" / "results"

PPO_VAL = [0.987, 0.997, 1.004, 0.991, 0.998, 1.011, 1.024, 1.015, 1.011, 0.988, 0.989,
           0.995, 0.988, 0.990, 0.995, 1.019, 1.023, 1.009, 1.004, 1.003, 0.990]
DQN_VAL = [1.025, 2.330, 1.344, 1.159, 1.207, 1.237, 1.214, 1.216, 1.296, 1.292, 1.234]

plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False})


def validation() -> None:
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=300)
    ax.plot([i * 0.1 for i in range(len(PPO_VAL))], PPO_VAL, marker="o", color="#1f5fa8", label="PPO (2.0 M steps)")
    ax.plot([i * 0.1 for i in range(len(DQN_VAL))], DQN_VAL, marker="s", color="#c2571a", label="DQN (1.0 M steps)")
    ax.axhline(1.0, color="#555555", lw=1, ls="--")
    ax.text(1.98, 1.003, "rule-based = 1.0", ha="right", va="bottom", fontsize=11, color="#555555")
    ax.annotate("both best at the warm start\n(PPO 0.987, DQN 1.025)", xy=(0, 0.987), xytext=(0.25, 1.75),
                arrowprops=dict(arrowstyle="->", color="#333333"), fontsize=11)
    ax.set_ylim(0.9, 2.45)
    ax.set_xlabel("Training steps (millions)")
    ax.set_ylabel("Validation score\n(RL wait / rule-based wait)")
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "fig_validation_curve.png")
    plt.close(fig)


def eval_wait() -> None:
    new = json.loads((RES / "evaluation_ppo_lefthand_20261208_181629.json").read_text())
    old = json.loads((RES / "evaluation_20261208_181704.json").read_text())
    periods = ["morning_rush", "midday", "evening_rush", "night"]
    names = ["Morning rush", "Midday", "Evening rush", "Night"]

    def wait(data, period, ctrl):
        return data["results"][period][ctrl]["avg_wait"] if "results" in data else data[period][ctrl]["avg_wait"]

    series = [("Fixed-time", new, "fixed_time", "#9aa3ad"), ("Rule-based", new, "rule_based", "#4c8c4a"),
              ("PPO", new, "rl", "#1f5fa8"), ("DQN", old, "rl_dqn", "#c2571a")]
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=300)
    w = 0.2
    for k, (label, data, ctrl, colour) in enumerate(series):
        vals = [wait(data, p, ctrl) for p in periods]
        xs = [i + (k - 1.5) * w for i in range(len(periods))]
        ax.bar(xs, vals, w, label=label, color=colour)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.2, f"{v:.0f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(range(len(periods)), names)
    ax.set_ylabel("Average wait per vehicle (s)")
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout()
    fig.savefig(OUT / "fig_eval_wait.png")
    plt.close(fig)


if __name__ == "__main__":
    validation()
    eval_wait()
    print("written", OUT / "fig_validation_curve.png", OUT / "fig_eval_wait.png")
