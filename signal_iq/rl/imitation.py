"""
signal_iq/rl/imitation.py
---------------------------
Behaviour-cloning warm start for PPO.

The rule-based controller is run in SUMO across all demand profiles; the PPO
policy network learns to reproduce its choices and the value network learns
the discounted return of those trajectories.  PPO then fine-tunes from this
point, so it starts at rule-based performance and only has to learn the
improvements, instead of discovering basic signal timing from scratch.
"""

from __future__ import annotations

import numpy as np
import torch as th

from signal_iq.rl.baselines import ActuatedPolicy
from signal_iq.rl.observation import build_observation
from signal_iq.rl.traffic_env import TrafficSignalEnv


SWITCH_WEIGHT = 5.0


def collect_expert(profiles: dict, episodes: int, gamma: float, seed: int = 50_000):
    """Returns (obs, actions, returns, weights); switch decisions are rare but decisive, so they weigh more."""
    env = TrafficSignalEnv(profiles=profiles, collect_metrics=False)
    expert = ActuatedPolicy()
    names = sorted(profiles)
    obs_all, act_all, ret_all, w_all = [], [], [], []
    for ep in range(episodes):
        env.reset(seed=seed + ep, options={"profile": names[ep % len(names)]})
        obs, acts, rews = [], [], []
        done = False
        while not done:
            snap = env.last_snapshot
            a = expert.select(snap)
            obs.append(build_observation(snap))
            acts.append(a)
            w_all.append(SWITCH_WEIGHT if a != snap.green_approach else 1.0)
            _, r, _, done, _ = env.step(a)
            rews.append(r)
        g, rets = 0.0, []
        for r in reversed(rews):
            g = r + gamma * g
            rets.append(g)
        obs_all += obs
        act_all += acts
        ret_all += rets[::-1]
    env.close()
    return (np.array(obs_all, np.float32), np.array(act_all, np.int64),
            np.array(ret_all, np.float32), np.array(w_all, np.float32))


def pretrain_q(model, obs: np.ndarray, actions: np.ndarray, returns: np.ndarray, weights: np.ndarray,
               epochs: int = 30, batch_size: int = 512, lr: float = 1e-3) -> tuple[float, float]:
    """
    DQN warm start: fit Q(s, expert action) to the expert's discounted return and keep every other
    action at least a margin below it (large-margin loss, as in DQfD), so the greedy policy starts
    as the rule-based controller.  Returns (overall, switch-decision) action-match accuracy.
    """
    q_net = model.policy.q_net
    opt = th.optim.Adam(q_net.parameters(), lr=lr)
    dev = model.policy.device
    o, a = th.as_tensor(obs, device=dev), th.as_tensor(actions, device=dev)
    r, w = th.as_tensor(returns, device=dev), th.as_tensor(weights, device=dev)
    margin = max(0.1 * float(r.std()), 1e-3)
    var = max(float(r.var()), 1e-6)       # returns are large (std ~46): unscaled, the value fit swamps the margin term
    n = len(o)
    for _ in range(epochs):
        perm = th.randperm(n, device=dev)
        for i in range(0, n, batch_size):
            idx = perm[i:i + batch_size]
            q = q_net(o[idx])
            q_expert = q.gather(1, a[idx].unsqueeze(1)).squeeze(1)
            penalty = th.full_like(q, margin).scatter(1, a[idx].unsqueeze(1), 0.0)
            large_margin = (q + penalty).max(dim=1).values - q_expert
            loss = (10.0 * (w[idx] * large_margin).sum() / w[idx].sum() / margin
                    + th.nn.functional.mse_loss(q_expert, r[idx]) / var)
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.policy.q_net_target.load_state_dict(q_net.state_dict())
    with th.no_grad():
        hit = (q_net(o).argmax(dim=1) == a).float()
        switch = w > 1.0
        return float(hit.mean()), float(hit[switch].mean()) if switch.any() else 1.0


def pretrain(model, obs: np.ndarray, actions: np.ndarray, returns: np.ndarray, weights: np.ndarray,
             epochs: int = 30, batch_size: int = 512, lr: float = 1e-3) -> tuple[float, float]:
    """Supervised policy + value fit; returns (overall, switch-decision) action-match accuracy."""
    policy = model.policy
    opt = th.optim.Adam(policy.parameters(), lr=lr)
    o = th.as_tensor(obs, device=policy.device)
    a = th.as_tensor(actions, device=policy.device)
    r = th.as_tensor(returns, device=policy.device)
    w = th.as_tensor(weights, device=policy.device)
    n = len(o)
    for epoch in range(epochs):
        perm = th.randperm(n, device=policy.device)
        for i in range(0, n, batch_size):
            idx = perm[i:i + batch_size]
            values, log_prob, _ = policy.evaluate_actions(o[idx], a[idx])
            loss = -(w[idx] * log_prob).sum() / w[idx].sum() + 0.5 * th.nn.functional.mse_loss(values.flatten(), r[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
    with th.no_grad():
        pred = policy.get_distribution(o).distribution.probs.argmax(dim=1)
        hit = (pred == a).float()
        switch = w > 1.0
        return float(hit.mean()), float(hit[switch].mean()) if switch.any() else 1.0
