Average vehicle wait (seconds), mean of 20 seeded episodes per period. "vs" = reduction in average wait (positive = the agent waits less).

| Period | Fixed-time | Rule-based | RL (PPO) | RL (DQN) | RL (PPO) vs fixed | RL (PPO) vs rule-based | RL (DQN) vs fixed | RL (DQN) vs rule-based |
|---|---|---|---|---|---|---|---|---|
| Morning rush | 99.3 | 38.2 | 38.5 | 38.0 | +61% | -1% | +62% | +1% |
| Midday | 37.4 | 20.5 | 20.3 | 20.6 | +46% | +1% | +45% | -0% |
| Evening rush | 98.2 | 65.4 | 67.1 | 65.8 | +32% | -3% | +33% | -1% |
| Night | 33.9 | 4.4 | 4.4 | 4.7 | +87% | +1% | +86% | -5% |

95th-percentile wait (s) and throughput (veh/h):

| Period | Fixed p95 | Rule p95 | PPO p95 | DQN p95 | Fixed veh/h | Rule veh/h | PPO veh/h | DQN veh/h |
|---|---|---|---|---|---|---|---|---|
| Morning rush | 284 | 97 | 101 | 100 | 1729 | 2025 | 2021 | 2028 |
| Midday | 86 | 55 | 54 | 57 | 1652 | 1682 | 1684 | 1685 |
| Evening rush | 282 | 152 | 154 | 152 | 1942 | 2090 | 2079 | 2086 |
| Night | 83 | 19 | 19 | 21 | 242 | 251 | 251 | 251 |
