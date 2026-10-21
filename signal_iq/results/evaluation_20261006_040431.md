Average vehicle wait (seconds), mean of 20 seeded episodes per period.

| Period | Fixed-time | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |
|---|---|---|---|---|---|
| Morning rush | 99.4 | 38.0 | 38.3 | +62% | -1% |
| Midday | 37.4 | 21.0 | 20.5 | +45% | +2% |
| Evening rush | 98.4 | 67.0 | 67.4 | +31% | -1% |
| Night | 33.9 | 4.5 | 4.4 | +87% | +2% |

95th-percentile wait (s) and throughput (veh/h):

| Period | Fixed p95 | Rule p95 | RL p95 | Fixed veh/h | Rule veh/h | RL veh/h |
|---|---|---|---|---|---|---|
| Morning rush | 284 | 99 | 98 | 1728 | 2028 | 2019 |
| Midday | 86 | 55 | 56 | 1651 | 1680 | 1684 |
| Evening rush | 282 | 156 | 159 | 1939 | 2083 | 2079 |
| Night | 83 | 20 | 19 | 242 | 251 | 252 |
