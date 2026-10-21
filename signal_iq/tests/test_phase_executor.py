import numpy as np

from signal_iq.config import ALL_RED_DURATION, MAX_GREEN_TIME, MIN_GREEN_TIME, YELLOW_DURATION
from signal_iq.controller.phase_executor import Phase, PhaseExecutor


def run(ex, seconds, queues=(1, 1, 1, 1)):
    seen = []
    for _ in range(seconds):
        ex.tick(1.0, queues)
        seen.append(ex.lights())
    return seen


def test_random_requests_never_conflict_and_always_clear():
    ex = PhaseExecutor()
    rng = np.random.default_rng(0)
    prev = ex.lights()
    for _ in range(20_000):
        r = rng.random()
        if r < 0.3:
            ex.request(int(rng.integers(0, 4)))
        elif r < 0.32:
            ex.preempt(int(rng.integers(0, 4)))
        elif r < 0.33:
            ex.hold_all_red()
        elif r < 0.35:
            ex.release()
        ex.tick(1.0, rng.integers(0, 5, 4))
        cur = ex.lights()
        assert sum(c != "R" for c in cur) <= 1
        for i in range(4):
            # green may only end through yellow; yellow only ends in red
            if prev[i] == "G":
                assert cur[i] in "GY"
            if prev[i] == "Y":
                assert cur[i] in "YR"
            # a new green never appears straight after another approach's yellow
            if cur[i] == "G" and prev[i] != "G":
                assert all(c == "R" for c in prev)
        prev = cur


def test_min_green_respected_for_normal_requests():
    ex = PhaseExecutor(start_approach=0)
    ex.request(2)
    seen = run(ex, MIN_GREEN_TIME - 1)
    assert all(l[0] == "G" for l in seen)
    seen = run(ex, 1 + YELLOW_DURATION + ALL_RED_DURATION + 1)
    assert "Y" in [l[0] for l in seen]
    assert ex.lights()[2] == "G"


def test_full_clearance_sequence_timing():
    ex = PhaseExecutor(start_approach=1)
    run(ex, MIN_GREEN_TIME)
    ex.request(3)
    seen = run(ex, YELLOW_DURATION + ALL_RED_DURATION + 1)
    assert seen[:YELLOW_DURATION] == [("R", "Y", "R", "R")] * YELLOW_DURATION
    assert seen[YELLOW_DURATION:YELLOW_DURATION + ALL_RED_DURATION] == [("R",) * 4] * ALL_RED_DURATION
    assert seen[-1] == ("R", "R", "R", "G")


def test_max_green_hands_over_to_longest_waiting_queue():
    ex = PhaseExecutor(start_approach=0)
    run(ex, MAX_GREEN_TIME + YELLOW_DURATION + ALL_RED_DURATION + 1, queues=(5, 0, 3, 0))
    assert ex.holder == 2


def test_max_green_keeps_green_when_nobody_else_waits():
    ex = PhaseExecutor(start_approach=0)
    run(ex, MAX_GREEN_TIME + 10, queues=(5, 0, 0, 0))
    assert ex.lights() == ("G", "R", "R", "R")


def test_preempt_skips_min_green_but_not_clearance():
    ex = PhaseExecutor(start_approach=0)
    ex.tick(1.0)
    ex.preempt(1)
    seen = run(ex, YELLOW_DURATION + ALL_RED_DURATION + 1)
    assert seen[0][0] == "Y"
    assert ex.lights()[1] == "G"


def test_all_red_hold_and_release():
    ex = PhaseExecutor(start_approach=0)
    ex.hold_all_red()
    run(ex, 30)
    assert ex.lights() == ("R",) * 4 and ex.held_all_red
    ex.release()
    run(ex, 2, queues=(0, 0, 4, 0))
    assert ex.phase == Phase.GREEN and ex.holder == 2
