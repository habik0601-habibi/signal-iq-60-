Average vehicle wait (seconds), mean of 20 seeded episodes per period. "vs" = reduction in average wait (positive = the agent waits less).

| Period | Fixed-time | Rule-based | RL (PPO) | RL (PPO) vs fixed | RL (PPO) vs rule-based |
|---|---|---|---|---|---|
| Morning rush | 99.3 | 38.2 | 38.6 | +61% | -1% |
| Midday | 37.4 | 20.5 | 20.1 | +46% | +2% |
| Evening rush | 98.2 | 65.4 | 66.7 | +32% | -2% |
| Night | 33.9 | 4.4 | 4.4 | +87% | +1% |

95th-percentile wait (s) and throughput (veh/h):

| Period | Fixed p95 | Rule p95 | PPO p95 | Fixed veh/h | Rule veh/h | PPO veh/h |
|---|---|---|---|---|---|---|
| Morning rush | 284 | 97 | 100 | 1729 | 2025 | 2024 |
| Midday | 86 | 55 | 55 | 1652 | 1682 | 1685 |
| Evening rush | 282 | 152 | 151 | 1942 | 2090 | 2080 |
| Night | 83 | 19 | 19 | 242 | 251 | 251 |
