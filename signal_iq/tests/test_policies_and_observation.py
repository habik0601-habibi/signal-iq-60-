import math

import numpy as np
import pytest

from signal_iq.config import MAX_GREEN_TIME, MIN_GREEN_TIME
from signal_iq.controller.rule_based_controller import SignalController
from signal_iq.rl.baselines import ActuatedPolicy, FixedTimePolicy
from signal_iq.rl.demand import DEFAULT_PROFILES, DemandProfile, load_profiles, save_profiles
from signal_iq.rl.observation import OBS_DIM, Snapshot, build_observation


def snap(counts=(0, 0, 0, 0), queues=(0, 0, 0, 0), green=0, elapsed=0.0, clearance=False,
         since=(0.0, 30.0, 30.0, 30.0), hour=12.0):
    return Snapshot(list(counts), list(queues), green, clearance, elapsed, list(since), hour)


# ---- rule-based formula (legacy controller used by ActuatedPolicy) ----------

def test_rule_based_gives_longest_green_to_busiest_lane():
    state = {
        "lane_0": {"count": 10, "density": 0.5, "queue_length": 8},
        "lane_1": {"count": 2, "density": 0.1, "queue_length": 1},
        "lane_2": {"count": 6, "density": 0.3, "queue_length": 4},
        "lane_3": {"count": 0, "density": 0.0, "queue_length": 0},
    }
    times = SignalController().decide(state)
    assert times["lane_0"] == MAX_GREEN_TIME and times["lane_3"] == MIN_GREEN_TIME
    assert times["lane_3"] < times["lane_1"] < times["lane_2"] < times["lane_0"]


def test_rule_based_equal_lanes_get_equal_mid_green_and_bad_weights_are_rejected():
    flat = {f"lane_{i}": {"count": 3, "density": 0.2, "queue_length": 2} for i in range(4)}
    assert set(SignalController().decide(flat).values()) == {(MIN_GREEN_TIME + MAX_GREEN_TIME) // 2}
    with pytest.raises(ValueError):
        SignalController(weight_density=0.5, weight_queue=0.5, weight_count=0.5)


# ---- policies --------------------------------------------------------------

def test_fixed_time_policy_switches_after_its_green_and_cycles_in_order():
    p = FixedTimePolicy(green=25.0)
    assert p.select(snap(green=1, elapsed=24.0)) == 1
    assert p.select(snap(green=1, elapsed=25.0)) == 2
    assert p.select(snap(green=3, elapsed=30.0)) == 0


def test_rule_based_policy_holds_during_min_green():
    p = ActuatedPolicy()
    s = snap(counts=(1, 15, 0, 0), queues=(1, 15, 0, 0), green=0, elapsed=MIN_GREEN_TIME - 1)
    assert p.select(s) == 0


def test_rule_based_policy_gaps_out_an_empty_approach():
    p = ActuatedPolicy()
    s = snap(counts=(0, 2, 0, 0), queues=(0, 2, 0, 0), green=0, elapsed=MIN_GREEN_TIME + 2)
    assert p.select(s) == 1


def test_rule_based_policy_keeps_green_when_current_is_still_busiest():
    p = ActuatedPolicy()
    s = snap(counts=(9, 3, 2, 1), queues=(8, 2, 1, 0), green=0, elapsed=MIN_GREEN_TIME + 5)
    assert p.select(s) == 0


# ---- observation -----------------------------------------------------------

def test_observation_shape_range_and_one_hot():
    obs = build_observation(snap(counts=(5, 0, 20, 40), queues=(2, 0, 20, 99), green=2, elapsed=30.0,
                                 clearance=True, since=(0.0, 60.0, 240.0, 10.0), hour=6.0))
    assert obs.shape == (OBS_DIM,) and obs.dtype == np.float32
    assert OBS_DIM == 20
    assert obs.min() >= -1.0 and obs.max() <= 1.0
    assert list(obs[8:12]) == [0.0, 0.0, 1.0, 0.0]         # holder one-hot
    assert obs[12] == pytest.approx(0.5)                    # green elapsed / 60
    assert obs[13] == 1.0                                   # in clearance
    assert obs[16] == 1.0 and obs[14] == 0.0                # since-green saturates at 1.0 (240 s > 120 s)


def test_observation_scales_counts_by_square_root_and_caps():
    obs = build_observation(snap(counts=(5, 0, 20, 40), queues=(5, 0, 20, 40)))
    assert obs[0] == pytest.approx(math.sqrt(5 / 20))
    assert obs[2] == 0.0
    assert obs[4] == 1.0 and obs[6] == 1.0                 # at and above the 20-vehicle cap
    assert obs[0] > 5 / 20                                  # one vehicle stays visible at low counts


def test_observation_encodes_time_of_day_on_a_circle():
    a = build_observation(snap(hour=0.0))
    b = build_observation(snap(hour=24.0))
    noon = build_observation(snap(hour=12.0))
    assert np.allclose(a[-2:], b[-2:], atol=1e-6)
    assert a[-1] == pytest.approx(1.0) and noon[-1] == pytest.approx(-1.0)


# ---- demand profiles ---------------------------------------------------------

def test_sample_hour_stays_inside_window_including_across_midnight():
    rng = np.random.default_rng(1)
    for name, p in DEFAULT_PROFILES.items():
        for _ in range(300):
            h = p.sample_hour(rng)
            if p.hour_start < p.hour_end:
                assert p.hour_start <= h <= p.hour_end, name
            else:
                assert h >= p.hour_start or h <= p.hour_end, name


def test_profiles_round_trip_and_defaults_when_file_missing(tmp_path):
    missing = tmp_path / "nope.json"
    assert load_profiles(str(missing)).keys() == DEFAULT_PROFILES.keys()
    path = tmp_path / "profiles.json"
    save_profiles({"x": DemandProfile("x", [0.1, 0.2, 0.3, 0.4], 8.0, 9.0)}, str(path))
    loaded = load_profiles(str(path))
    assert list(loaded) == ["x"] and loaded["x"].rates == [0.1, 0.2, 0.3, 0.4]
