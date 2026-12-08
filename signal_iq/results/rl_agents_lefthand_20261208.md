# RL agents on the left-hand SUMO network (2026-12-08)

Average vehicle wait (seconds), mean of 20 seeded episodes per period, same seeds for every controller.
Sources: `evaluation_ppo_lefthand_20261208_181629.*` (new PPO) and `evaluation_20261208_181704.*` (old PPO and DQN).

| Period | Fixed-time | Rule-based | PPO, retrained (now default) | PPO, old (right-hand) | DQN |
|---|---|---|---|---|---|
| Morning rush | 99.3 | 38.2 | 38.6 | 38.5 | 38.0 |
| Midday | 37.4 | 20.5 | 20.1 | 20.3 | 20.6 |
| Evening rush | 98.2 | 65.4 | 66.7 | 67.1 | 65.8 |
| Night | 33.9 | 4.4 | 4.4 | 4.4 | 4.7 |

- Every RL agent cuts average wait by 32-87 % against the fixed-time plan.
- Against the rule-based controller every agent is within about +/-2 % (DQN night -5 %), which is
  inside the episode-to-episode spread: the RL agents match it, they do not beat it.
- PPO was retrained for 2M steps on the left-hand network (6 workers, imitation warm start, 98.4 % action
  match). The best validation checkpoint was the warm start itself (0.987 x rule-based wait); online
  training moved between 0.988 and 1.024 and never improved on it.
- DQN (1M steps, warm start 93.1 % match): best validation 1.025, also at the warm start.
- Interpretation: on a single four-way junction the queue-based rule controller is already close to the
  best achievable; the remaining wait is set by demand. Validation uses seeds disjoint from these.
