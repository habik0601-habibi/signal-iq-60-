Average vehicle wait (seconds), mean of 20 seeded episodes per period.

| Period | Fixed-time | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |
|---|---|---|---|---|---|
| Islamabad peak (est.) | 99.4 | 53.8 | 52.8 | +47% | +2% |
| Islamabad daytime (est.) | 38.4 | 16.8 | 16.6 | +57% | +1% |
| Islamabad light (est.) | 33.4 | 11.4 | 11.2 | +66% | +2% |

95th-percentile wait (s) and throughput (veh/h):

| Period | Fixed p95 | Rule p95 | RL p95 | Fixed veh/h | Rule veh/h | RL veh/h |
|---|---|---|---|---|---|---|
| Islamabad peak (est.) | 239 | 139 | 139 | 1928 | 2119 | 2116 |
| Islamabad daytime (est.) | 87 | 50 | 51 | 1435 | 1478 | 1478 |
| Islamabad light (est.) | 84 | 40 | 40 | 602 | 617 | 618 |

Source of the demand: ESTIMATED Islamabad-style traffic (data/islamabad_profiles.json), set by visual
inspection of about 2 minutes of Islamabad Police Safe City footage and cross-checked with YOLOv8m +
ByteTrack counts (385 tracked vehicles; 30% motorbikes used in the simulation). Peak is extrapolated:
no rush-hour footage was available. The RL agent was NOT retrained on this traffic; it was trained on
the synthetic profiles with 22% motorbikes, so this is also a test of how it copes with a different mix.
