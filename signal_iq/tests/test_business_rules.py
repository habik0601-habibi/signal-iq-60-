"""
Business-rule tests for the safety layer (Appendix E decision table).

Each ``test_rule_n_*`` function implements one reduced rule of the decision
table for ``PhaseExecutor``.  Conditions marked "-" (do not care) in the
reduced rule are exercised by looping over their possible values, so the test
also checks that the reduction was legitimate.

Conditions   C1 a different approach is requested
             C2 minimum green has elapsed
             C3 operator pre-emption is active
             C4 operator all-red hold is active
             C5 maximum green is reached and another approach has a queue
"""

from signal_iq.config import ALL_RED_DURATION, MAX_GREEN_TIME, MIN_GREEN_TIME, YELLOW_DURATION
from signal_iq.controller.phase_executor import Phase, PhaseExecutor

CLEARANCE = int(YELLOW_DURATION + ALL_RED_DURATION)       # seconds between two greens
NOBODY = (0, 0, 0, 0)


def advance(ex, seconds, queues=NOBODY):
    """Tick the executor once per second and return the light states seen."""
    seen = []
    for _ in range(int(seconds)):
        ex.tick(1.0, queues)
        seen.append(ex.lights())
    return seen


def only(index, colour):
    """Light tuple in which only *index* is non-red."""
    lights = ["R"] * 4
    lights[index] = colour
    return tuple(lights)


def assert_clearance_to(seen, old, new):
    """*seen* starts with the yellow of *old*, then all-red, then green for *new*."""
    y, a = int(YELLOW_DURATION), int(ALL_RED_DURATION)
    assert seen[:y] == [only(old, "Y")] * y
    assert seen[y:y + a] == [("R",) * 4] * a
    assert seen[y + a] == only(new, "G")


def executor_with_history():
    """Green order 0 -> 3 -> 1, so approach 2 has waited longest and 3 the least."""
    ex = PhaseExecutor(start_approach=0)
    for nxt in (3, 1):
        advance(ex, MIN_GREEN_TIME)
        ex.request(nxt)
        advance(ex, CLEARANCE + 1)
        assert ex.holder == nxt and ex.phase == Phase.GREEN
    return ex


# --------------------------------------------------------------------------
# Reduced rules of the decision table
# --------------------------------------------------------------------------

def test_rule_1_all_red_hold_wins_over_every_other_condition():
    """R1: C4 = Y (other conditions "-"): yellow, then all-red held until released."""
    variants = [
        # (seconds of green before the hold, request after the hold, queues elsewhere)
        (1, None, NOBODY),              # C2 not met, nothing requested
        (1, 2, NOBODY),                 # C1 met, C2 not met
        (20, 2, NOBODY),                # C1 and C2 met
        (MAX_GREEN_TIME - 1, None, (0, 3, 3, 0)),   # maximum green about to be reached with a queue (C5)
    ]
    for green_seconds, request, queues in variants:
        ex = PhaseExecutor(start_approach=0)
        advance(ex, green_seconds, queues)
        ex.hold_all_red()
        if request is not None:
            ex.request(request)
        seen = advance(ex, 120, queues)
        y = int(YELLOW_DURATION)
        assert seen[:y] == [only(0, "Y")] * y                 # clearance still runs
        assert all(lights == ("R",) * 4 for lights in seen[y:])   # then stays red for the rest
        assert ex.held_all_red
        ex.release()
        advance(ex, CLEARANCE, (0, 0, 4, 0))
        assert ex.phase == Phase.GREEN and ex.holder == 2     # control resumes after release


def test_rule_2_preemption_skips_minimum_green_but_keeps_clearance():
    """R2: C1 = Y, C3 = Y, C4 = N (C2, C5 "-"): yellow now, all-red, then the pre-empted approach."""
    for green_seconds in (1, MIN_GREEN_TIME, 25):             # C2 not met / just met / met
        ex = PhaseExecutor(start_approach=0)
        advance(ex, green_seconds)
        ex.preempt(3)
        seen = advance(ex, CLEARANCE + 1)
        assert_clearance_to(seen, old=0, new=3)
        assert all(sum(c != "R" for c in lights) <= 1 for lights in seen)


def test_rule_3_normal_request_switches_once_minimum_green_has_elapsed():
    """R3: C1 = Y, C2 = Y, C3 = N, C4 = N (C5 "-"): yellow, all-red, then the requested approach."""
    # (tick at which the request is evaluated, queues). The last variant evaluates the request
    # on the very tick at which maximum green is reached while approach 2 is waiting (C5 = Y):
    # the explicit request (approach 1) must win over the starvation handover (approach 2).
    for evaluated_at, queues in [(MIN_GREEN_TIME, NOBODY), (35, NOBODY), (MAX_GREEN_TIME, (0, 0, 5, 0))]:
        ex = PhaseExecutor(start_approach=0)
        advance(ex, evaluated_at - 1, queues)
        assert ex.lights() == only(0, "G")
        ex.request(1)
        seen = advance(ex, CLEARANCE + 1, queues)
        assert_clearance_to(seen, old=0, new=1)


def test_rule_4_request_before_minimum_green_keeps_the_current_green():
    """R4: C1 = Y, C2 = N, C3 = N, C4 = N: stay green for the full minimum green, then switch."""
    ex = PhaseExecutor(start_approach=0)
    ex.request(2)
    seen = advance(ex, MIN_GREEN_TIME - 1)
    assert seen == [only(0, "G")] * (MIN_GREEN_TIME - 1)       # 9 s: still green
    seen = advance(ex, CLEARANCE + 1)                          # the 10th second starts the yellow
    assert_clearance_to(seen, old=0, new=2)


def test_rule_5_max_green_hands_over_to_the_longest_waiting_approach_with_a_queue():
    """R5: C1 = N, C2 = Y, C4 = N, C5 = Y (C3 "-"): handover to the longest-waiting approach with a queue."""
    queues = (0, 0, 2, 6)           # 3 has the longer queue, 2 has waited longer since its last green
    for with_preemption in (False, True):
        ex = executor_with_history()
        assert ex.since_green[2] > ex.since_green[3]
        if with_preemption:
            ex.preempt(ex.holder)   # C3 = Y, but it asks for the approach that is already green
        seen = advance(ex, MAX_GREEN_TIME - 1, queues)
        assert all(lights == only(1, "G") for lights in seen)  # still green one second before the limit
        seen = advance(ex, CLEARANCE + 1, queues)
        assert_clearance_to(seen, old=1, new=2)                 # waited longest, not the longest queue


def test_rule_6_green_is_kept_when_nothing_is_requested_or_nobody_waits():
    """R6: C1 = N, C4 = N, C5 = N (C2, C3 "-"): the current approach stays green."""
    variants = [
        # (setup applied to a fresh executor, seconds to run, queues)
        ("nothing requested", 5, NOBODY),
        ("nothing requested, past minimum green", 30, (0, 4, 0, 0)),
        ("own approach re-requested", 30, (3, 0, 0, 0)),
        ("pre-empt the current approach", 30, NOBODY),
        ("max green passed, nobody waits", MAX_GREEN_TIME + 20, NOBODY),
        ("max green passed, only the holder has a queue", MAX_GREEN_TIME + 20, (6, 0, 0, 0)),
    ]
    for label, seconds, queues in variants:
        ex = PhaseExecutor(start_approach=0)
        if label.startswith("own approach"):
            ex.request(2)        # a pending request ...
            ex.request(0)        # ... is cancelled by asking for the approach that is green
        elif label.startswith("pre-empt"):
            ex.preempt(0)
        seen = advance(ex, seconds, queues)
        assert seen == [only(0, "G")] * int(seconds), label
        assert ex.holder == 0


# --------------------------------------------------------------------------
# Supporting tests for the stated business-rule values and operator modes
# --------------------------------------------------------------------------

def test_business_rule_values_match_the_specification():
    """BR-01 to BR-04: 10 s minimum green, 60 s maximum green, 3 s yellow, 1 s all-red."""
    ex = PhaseExecutor()
    assert (ex.min_green, ex.max_green, ex.yellow, ex.all_red) == (10.0, 60.0, 3.0, 1.0)


def test_operator_all_red_hold_and_preemption_cancel_each_other():
    """C3 and C4 are never active together: the newer operator command replaces the older one."""
    ex = PhaseExecutor(start_approach=0)
    advance(ex, 2)
    ex.hold_all_red()
    advance(ex, 8)
    assert ex.held_all_red
    ex.preempt(2)                                   # replaces the hold
    seen = advance(ex, CLEARANCE + 1)
    assert not ex.held_all_red and ex.holder == 2 and seen[-1] == only(2, "G")

    ex = PhaseExecutor(start_approach=0)
    ex.preempt(3)
    ex.hold_all_red()                               # replaces the pre-emption
    advance(ex, 30)
    assert ex.lights() == ("R",) * 4 and ex.held_all_red
