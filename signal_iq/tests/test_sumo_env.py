import numpy as np

from signal_iq.rl.observation import OBS_DIM
from signal_iq.rl.traffic_env import TrafficSignalEnv


def test_short_sumo_episode_runs_and_reports_metrics():
    env = TrafficSignalEnv(episode_seconds=150)
    obs, info = env.reset(seed=3, options={"profile": "morning_rush"})
    assert obs.shape == (OBS_DIM,) and env.observation_space.contains(obs)
    done, steps, summary = False, 0, None
    while not done:
        obs, reward, _, done, info = env.step(steps % 4)
        assert np.isfinite(reward) and reward <= 0
        steps += 1
    summary = info["summary"]
    assert steps == 30
    assert summary["profile"] == "morning_rush" and summary["vehicles"] > 0
    assert summary["avg_wait"] >= 0 and summary["throughput_vph"] > 0
    env.close()


def test_detection_zone_never_reports_more_stopped_than_present():
    env = TrafficSignalEnv(episode_seconds=100, obs_noise=0.0)
    env.reset(seed=1, options={"profile": "evening_rush"})
    for _ in range(20):
        env.step(0)
        s = env.last_snapshot
        assert all(q <= c for q, c in zip(s.queues, s.counts))
    env.close()
