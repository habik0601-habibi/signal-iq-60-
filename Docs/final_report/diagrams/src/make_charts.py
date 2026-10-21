"""Charts from the real training log and evaluation JSON (no smoothing, no invented values)."""
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(r"D:\Signal-IQ FYP_Antigravity")
OUT = ROOT / "Docs" / "final_report" / "diagrams"
LOG = (ROOT / "signal_iq" / "results" / "train_log.txt").read_text(encoding="utf-8", errors="ignore")
EVAL = json.loads(next((ROOT / "signal_iq" / "results").glob("evaluation_2*.json")).read_text())

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100})

# ---- reward curve (ep_rew_mean vs total_timesteps, one point per PPO iteration) ----------------
steps, rews = [], []
t = r = None
for line in LOG.splitlines():
    m = re.search(r"ep_rew_mean\s*\|\s*(-?[\d.]+)", line)
    if m:
        r = float(m.group(1))
    m = re.search(r"total_timesteps\s*\|\s*(\d+)", line)
    if m and r is not None:
        steps.append(int(m.group(1)))
        rews.append(r)
        r = None
val = [(int(a), float(b)) for a, b in re.findall(r"\[validation @ (\d+)\] wait vs rule-based = ([\d.]+)", LOG)]

fig, ax = plt.subplots(figsize=(7.2, 3.6))
ax.plot([s / 1e6 for s in steps], rews, color="#1f4e79", lw=1.4)
ax.axvline(0.5, color="#c0392b", ls="--", lw=1)
ax.text(0.51, min(rews) + 0.04 * (max(rews) - min(rews)), "chosen checkpoint\n(500,000 steps)", color="#c0392b", fontsize=9)
ax.set_xlabel("Training steps (millions)")
ax.set_ylabel("Mean episode reward")
ax.set_title("PPO training reward (mean of recent episodes)")
ax.grid(alpha=0.25)
fig.tight_layout()
fig.savefig(OUT / "fig_reward_curve.png", dpi=200)
plt.close(fig)

# ---- validation curve ------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 3.4))
ax.plot([s / 1e6 for s, _ in val], [v for _, v in val], marker="o", color="#1f4e79", lw=1.4)
ax.axhline(1.0, color="grey", ls=":", lw=1)
best = min(val, key=lambda x: x[1])
ax.annotate("best: %.3f at %d steps" % (best[1], best[0]), xy=(best[0] / 1e6, best[1]), xytext=(best[0] / 1e6 + 0.15, best[1] - 0.012),
            arrowprops=dict(arrowstyle="->", color="#c0392b"), color="#c0392b", fontsize=9)
ax.set_xlabel("Training steps (millions)")
ax.set_ylabel("Wait relative to rule-based (1.0 = equal)")
ax.set_title("Validation score at each checkpoint (lower is better)")
ax.grid(alpha=0.25)
fig.tight_layout()
fig.savefig(OUT / "fig_validation_curve.png", dpi=200)
plt.close(fig)

# ---- evaluation bars ---------------------------------------------------------------------------------
periods = ["morning_rush", "midday", "evening_rush", "night"]
labels = ["Morning rush", "Midday", "Evening rush", "Night"]
ctrls = [("fixed_time", "Fixed-time", "#7f8c8d"), ("rule_based", "Rule-based", "#2e75b6"), ("rl", "RL (PPO)", "#1f4e79")]


def grouped(metric, ylabel, title, fname, fmt="%.1f"):
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    w = 0.26
    for k, (key, name, col) in enumerate(ctrls):
        xs = [i + (k - 1) * w for i in range(4)]
        vals = [EVAL[p][key][metric] for p in periods]
        bars = ax.bar(xs, vals, w, label=name, color=col)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt % v, ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(range(4))
    ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / fname, dpi=200)
    plt.close(fig)


grouped("avg_wait", "Average wait per vehicle (s)", "Average vehicle wait by period (SUMO, 20 episodes each)", "fig_eval_wait.png")
grouped("p95_wait", "95th-percentile wait (s)", "95th-percentile wait by period", "fig_eval_p95_throughput.png", fmt="%.0f")
print("charts written", len(steps), "reward points,", len(val), "validation points")
