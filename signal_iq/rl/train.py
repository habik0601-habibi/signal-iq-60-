"""
signal_iq/rl/train.py
-----------------------
Train a PPO or DQN agent in SUMO on all demand profiles mixed together (a profile
is drawn at random each episode) and save it to ``models/rl_model.zip`` (PPO) or
``models/rl_dqn.zip`` (DQN).

1. Warm start: imitate the rule-based controller (PPO: policy + value networks;
   DQN: Q-network with a large-margin loss).
2. Fine-tuning in SUMO with parallel workers (libsumo allows one SUMO per
   process, hence SubprocVecEnv).
3. Checkpoint selection: every ``--eval-every`` steps the policy is scored on a
   validation set of seeds (disjoint from the seeds ``evaluate.py`` reports),
   and only the best checkpoint is kept.

    python -m signal_iq.rl.train --timesteps 1000000
    python -m signal_iq.rl.train --algo dqn --timesteps 1000000
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
from stable_baselines3 import DQN, PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv

from signal_iq.config import CHECKPOINT_DIR, RL_DQN_PATH, RL_MODEL_PATH
from signal_iq.rl.baselines import ActuatedPolicy
from signal_iq.rl.demand import load_profiles
from signal_iq.rl.evaluate import run_episode
from signal_iq.rl.imitation import collect_expert, pretrain, pretrain_q
from signal_iq.rl.model_registry import ModelRegistry
from signal_iq.rl.observation import build_observation
from signal_iq.rl.traffic_env import TrafficSignalEnv

VALIDATION_SEED = 20_000
GAMMA = 0.99


class _ModelPolicy:
    name = "candidate"

    def __init__(self, model) -> None:
        self.model = model

    def reset(self) -> None:
        pass

    def select(self, snap) -> int:
        action, _ = self.model.predict(build_observation(snap), deterministic=True)
        return int(action)


class Validator:
    """Average wait relative to the rule-based controller on fixed validation seeds (lower is better)."""

    def __init__(self, profiles: dict, episodes: int) -> None:
        self.env = TrafficSignalEnv(profiles=profiles)
        self.profiles = sorted(profiles)
        self.episodes = episodes
        self.reference = {p: self._wait(ActuatedPolicy(), p) for p in self.profiles}

    def _wait(self, policy, profile: str) -> float:
        runs = [run_episode(self.env, policy, VALIDATION_SEED + k, profile) for k in range(self.episodes)]
        return float(np.mean([r["avg_wait"] for r in runs]))

    def score(self, model) -> tuple[float, dict]:
        waits = {p: self._wait(_ModelPolicy(model), p) for p in self.profiles}
        ratio = float(np.mean([waits[p] / max(self.reference[p], 1e-6) for p in self.profiles]))
        return ratio, waits


class BestCheckpoint(BaseCallback):
    def __init__(self, validator: Validator, every: int, out: Path, initial_score: float) -> None:
        super().__init__()
        self.validator = validator
        self.every = every
        self.out = out
        self.best = initial_score
        self._next = every

    def _on_step(self) -> bool:
        if self.num_timesteps >= self._next:
            self._next += self.every
            score, waits = self.validator.score(self.model)
            tag = ""
            if score < self.best:
                self.best = score
                self.model.save(str(self.out))
                tag = "  <- new best, saved"
            print(f"[validation @ {self.num_timesteps}] wait vs rule-based = {score:.3f} "
                  f"{ {k: round(v, 1) for k, v in waits.items()} }{tag}", flush=True)
        return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--algo", choices=["ppo", "dqn"], default="ppo")
    ap.add_argument("--timesteps", type=int, default=1_000_000)
    ap.add_argument("--n-envs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--bc-episodes", type=int, default=240, help="0 trains from scratch")
    ap.add_argument("--eval-every", type=int, default=100_000)
    ap.add_argument("--val-episodes", type=int, default=6)
    ap.add_argument("--out", default=None, help="default models/rl_model.zip (PPO) or models/rl_dqn.zip (DQN)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)

    out = Path(args.out or (RL_DQN_PATH if args.algo == "dqn" else RL_MODEL_PATH))
    out.parent.mkdir(parents=True, exist_ok=True)
    profiles = load_profiles()
    print(f"Training {args.algo.upper()} on profiles:", ", ".join(profiles), flush=True)

    env = make_vec_env(
        lambda: TrafficSignalEnv(profiles=profiles, collect_metrics=False),
        n_envs=args.n_envs,
        seed=args.seed,
        vec_env_cls=SubprocVecEnv,
    )
    warm = args.bc_episodes > 0
    if args.algo == "dqn":
        model = DQN(
            "MlpPolicy",
            env,
            learning_rate=5e-5 if warm else 2.5e-4,
            buffer_size=300_000,
            learning_starts=5_000 if warm else 20_000,
            batch_size=256,
            gamma=GAMMA,
            train_freq=1,              # every vector step = one transition from each of the n_envs workers
            gradient_steps=2,
            target_update_interval=10_000,
            exploration_fraction=0.2,
            exploration_initial_eps=0.10 if warm else 1.0,
            exploration_final_eps=0.02,
            policy_kwargs=dict(net_arch=[128, 128]),
            seed=args.seed,
            device="cpu",
            verbose=1,
        )
    else:
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=3e-5 if warm else 3e-4,
            n_steps=1024 if warm else 512,
            batch_size=2048 if warm else 1024,
            n_epochs=4 if warm else 8,
            gamma=GAMMA,
            gae_lambda=0.95,
            clip_range=0.1 if warm else 0.2,
            ent_coef=0.001 if warm else 0.01,
            policy_kwargs=dict(net_arch=[128, 128]),
            seed=args.seed,
            device="cpu",
            verbose=1,
        )

    validator = Validator(profiles, args.val_episodes)
    print("Rule-based validation waits:", {k: round(v, 1) for k, v in validator.reference.items()}, flush=True)

    if warm:
        print(f"Collecting {args.bc_episodes} rule-based episodes for the warm start ...", flush=True)
        obs, acts, rets, weights = collect_expert(profiles, args.bc_episodes, GAMMA)
        acc, acc_switch = (pretrain_q if args.algo == "dqn" else pretrain)(model, obs, acts, rets, weights)
        print(f"Imitation: {len(obs)} samples, action match {acc:.1%} (switch decisions {acc_switch:.1%})", flush=True)

    start_score, waits = validator.score(model)
    ckpt_dir = CHECKPOINT_DIR if args.algo == "ppo" else str(Path(CHECKPOINT_DIR).with_name("checkpoints_dqn"))
    registry = ModelRegistry(checkpoint_dir=ckpt_dir, active_path=str(out))
    if out.is_file():
        registry.snapshot(note="kept before retraining")
    model.save(str(out))
    print(f"[validation @ 0] wait vs rule-based = {start_score:.3f} {waits}", flush=True)

    checkpoint = BestCheckpoint(validator, args.eval_every, out, start_score)
    model.learn(total_timesteps=args.timesteps, progress_bar=False, callback=checkpoint)
    final, _ = validator.score(model)
    if final < checkpoint.best:
        checkpoint.best = final
        model.save(str(out))
    print(f"Best validation score {checkpoint.best:.3f} (1.0 = rule-based); saved model at {out}")
    entry = registry.snapshot(score=checkpoint.best, note=f"{args.timesteps} steps")
    print(f"Checkpoint {entry['file']} (last {registry.keep} kept; roll back with python -m signal_iq.rl.model_registry)")


if __name__ == "__main__":
    main()
