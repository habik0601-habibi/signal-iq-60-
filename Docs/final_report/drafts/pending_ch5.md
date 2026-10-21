# Pending items for Chapter 5 and Appendix E

- Screenshots in screenshots\ were captured before the override-countdown fix and the clip-loop fix; they have not been retaken. Functional rows 7-11 are single manual runs (screenshots\MANIFEST.md).
- Chapter 2 and Appendix E use BR-01..BR-07 for the safety layer (the task text said six).
- Counts quoted (51 tests, 6.29 s) come from the run saved in benchmarks\pytest_final.txt; re-run and update if tests change.
- Noted, not fixed: PhaseExecutor.preempt keeps its flag until the next green, so a later request for a different approach would skip the minimum green (not triggered by the edge code).
- No figures are referenced.
