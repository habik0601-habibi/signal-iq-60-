# Appendix E

## Business rules testing

The business rules of the signal safety layer (`PhaseExecutor`, module M5) are tested with the decision-table technique. The rules BR-01 to BR-07 are those of Chapter 2 (Table @tbl:br); Table @tbl:bt_br shows which reduced rule below tests each of them.

Table [id=bt_br]: Safety-layer business rules and the rules that test them
| ID | Rule | Tested by |
|---|---|---|
| BR-01 | A green lasts at least 10 s before a normal switch | R3, R4 |
| BR-02 | A green lasts at most 60 s; then it passes to the waiting approach with a queue that has waited longest, or stays if nobody waits | R5, R6 |
| BR-03 | Every green ends with a yellow of 3 s | R2, R3 |
| BR-04 | A new green starts only after 1 s of all-red | R2, R3 |
| BR-05 | At most one approach shows a non-red light | all rules; random test of Chapter 5 |
| BR-06 | An operator override skips only the minimum green; yellow and all-red are kept | R2 |
| BR-07 | An all-red hold lasts until the operator releases it | R1 |

### Methodology

1. Identify the conditions that change the outcome of one clock tick while an approach holds green, by reading `phase_executor.py` (`request`, `preempt`, `hold_all_red`, `tick`).
2. List every combination of conditions (full table) with the action the code takes; mark combinations that cannot occur.
3. Combine rules where a condition does not change the outcome (marked "-"), giving the reduced table.
4. Write one test case per reduced rule and run it with pytest.

Conditions: C1, a different approach is requested; C2, minimum green (10 s) has elapsed; C3, operator pre-emption is active; C4, an operator all-red hold is active; C5, maximum green (60 s) is reached and another approach has a queue. Actions: A1, keep green (also when maximum green is reached but nobody waits, since C5 is then false); A2, yellow 3 s, all-red 1 s, then green for the requested approach; A3, yellow, then all-red held until release; A4, yellow, all-red, then green for the longest-waiting approach that has a queue.

### Full decision table

Five binary conditions give 32 rules. Table @tbl:bt_full shows the 16 rules with C4 = N. Rules 17 to 32 repeat the same 16 combinations with C4 = Y: the hold wins over every other condition, so the six reachable ones (the combinations of rules 3, 4, 8, 11, 12 and 16) all give A3. Fourteen rules in all cannot occur: C5 implies C2 (60 s is longer than 10 s), and C3 and C4 exclude each other because `hold_all_red` clears a pre-emption and `preempt` clears a hold.

Table [id=bt_full]: Full decision table for C4 = N (rules 1 to 16)
| Rule | C1 | C2 | C3 | C5 | Action |
|---|---|---|---|---|---|
| 1 | Y | Y | Y | Y | A2 |
| 2 | Y | Y | Y | N | A2 |
| 3 | Y | Y | N | Y | A2 |
| 4 | Y | Y | N | N | A2 |
| 5 | Y | N | Y | Y | Not reachable |
| 6 | Y | N | Y | N | A2 |
| 7 | Y | N | N | Y | Not reachable |
| 8 | Y | N | N | N | A1 |
| 9 | N | Y | Y | Y | A4 |
| 10 | N | Y | Y | N | A1 |
| 11 | N | Y | N | Y | A4 |
| 12 | N | Y | N | N | A1 |
| 13 | N | N | Y | Y | Not reachable |
| 14 | N | N | Y | N | A1 |
| 15 | N | N | N | Y | Not reachable |
| 16 | N | N | N | N | A1 |

### Reduced decision table

Rules with the same action were combined where the omitted condition makes no difference. R1 covers all reachable rules with C4 = Y; R2 covers rules 1, 2 and 6; R3 rules 3 and 4; R4 rule 8; R5 rules 9 and 11; R6 rules 10, 12, 14 and 16.

Table [id=bt_rules]: Reduced decision table for PhaseExecutor
| Rule and action | C1 | C2 | C3 | C4 | C5 |
|---|---|---|---|---|---|
| R1: A3, hold all-red | - | - | - | Y | - |
| R2: A2, pre-empted approach after clearance | Y | - | Y | N | - |
| R3: A2, requested approach after clearance | Y | Y | N | N | - |
| R4: A1, keep green until minimum green | Y | N | N | N | - |
| R5: A4, hand over to longest-waiting queue | N | Y | - | N | Y |
| R6: A1, keep green | N | - | - | N | N |

### Test cases

Six reduced rules give six test cases (Table @tbl:bt_cases), in `signal_iq\tests\test_business_rules.py`. Each test loops over the values of its "-" conditions, so it also checks that the combination was legitimate. In the final run (51 tests passed, `benchmarks\pytest_final.txt`) all six passed. As a check that the tests can fail, three deliberate faults (hand-over by longest queue, ignored minimum green, ignored hold) were applied to the executor in memory and each was detected; no source file was changed.

Table [id=bt_cases]: Test cases derived from the reduced rules
| Case | Rule and inputs | Expected result | pytest test | Actual result |
|---|---|---|---|---|
| TC1 | R1: hold at 1 s, 20 s, 59 s of green, with and without a request or queues | Yellow 3 s, then all red for 120 s; green only after release | test_rule_1_all_red_hold_wins_over_every_other_condition | Passed |
| TC2 | R2: pre-empt approach 3 at 1 s, 10 s, 25 s | Yellow 3 s, all-red 1 s, green on 3 | test_rule_2_preemption_skips_minimum_green_but_keeps_clearance | Passed |
| TC3 | R3: request approach 1 on the tick at 10 s, 35 s, 60 s (approach 2 waiting at 60 s) | Yellow, all-red, green on 1, not 2 | test_rule_3_normal_request_switches_once_minimum_green_has_elapsed | Passed |
| TC4 | R4: request approach 2 at 0 s | Green kept 9 ticks; 10th tick starts yellow; then green on 2 | test_rule_4_request_before_minimum_green_keeps_the_current_green | Passed |
| TC5 | R5: 60 s green; queue 2 on approach 2, 6 on approach 3; with and without pre-emption of the holder | Green kept 59 ticks; then approach 2 (waited longest), not 3 | test_rule_5_max_green_hands_over_to_the_longest_waiting_approach_with_a_queue | Passed |
| TC6 | R6: no request, own approach re-requested, pre-empt own approach; 80 s with nobody waiting or only the holder queued | Approach 0 stays green | test_rule_6_green_is_kept_when_nothing_is_requested_or_nobody_waits | Passed |

Two supporting tests also passed: one checks the values 10, 60, 3 and 1 s (BR-01 to BR-04), the other checks that C3 and C4 replace each other. BR-05 is covered by the 20,000-step random test of Chapter 5.

Observation from reading the code: `preempt` leaves its flag set until the next green is granted, so a later `request` for a different approach would also skip the minimum green. The edge controller always requests the pre-empted approach itself, so the case does not occur now. It was not changed.
