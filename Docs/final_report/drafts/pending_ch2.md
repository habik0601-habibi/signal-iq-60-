# Pending items: Chapter 2 and Appendix A

## [PENDING] markers used in the text
- [PENDING: repository link and history] - ch02_requirements.md, Table constraints, CON-8 (project folder is not a Git repository).
- [PENDING: usability study] - ch02_requirements.md, Table nfr_use, USE-5 (SRS 10-minute learnability target).
- [PENDING: benchmark] - ch02_requirements.md, Table nfr_per, PER-6 (dashboard load time; not measured in BENCHMARKS.md).

## Figure files referenced
All referenced files exist: diagrams/fig_use_case.png, diagrams/fig_context.png, screenshots/dashboard_home.png, screenshots/detail_simulation_top.png, screenshots/detail_simulation_bottom.png. None missing.

## Items for the authors to confirm
- The reasons for the changed timings (SRS 15/90/3 s vs built 10/60/1 s) and the YOLO threshold (0.50 vs 0.40) are not recorded anywhere; the "Note" column in Table changes states only that they are configuration values and that the accuracy effect is unmeasured. Add a reason if you have one.
- Browser name and version used for the screenshots is not recorded (Table sw_if, SI-18 says "Not recorded").
- The default YOLO weight in config.py (and in `start_all.BAT video`, which passes no --yolo) is YOLOv8m (7.0 FPS on this CPU), so PER-1 is tagged Partially implemented. If the launcher or config is changed to YOLOv8n, upgrade PER-1 to Implemented.
- The digital twin canvas spawns vehicle dots at random (AerialView.tsx); it is not driven by the measured counts. FR2.4 and FRM2.5 are tagged Partially implemented for this reason. Other chapters (screenshots section in 4.5) should not describe the dots as detections.
- An all-red hold that outlives a server outage is stated "by the code, not tested" (Section 2.7.1).

## Condensing note (final pass)
- Ids removed from Chapter 2: fr_format, fr_m1, fr_m2, fr_m3, fr_backend, fr_safety, fr_link, fr_tools (replaced by the single table fr, 28 requirements FR1.1 to FR7.4), hw_if and commands (folded into text). Requirement ids were renumbered (CON-1..CON-8, OE-1..OE-6, SI-1..SI-10, USE-1..USE-5, PER-1..PER-6, SEC-1..SEC-6, REL-1..REL-5); no other draft cites them.
- Ids removed from Appendix A: uc01, uc10 (only UC-02 specified, per coordinator). Ids kept: context, users_a, uc02, m1, m2, m3, a_fr_m1..a_fr_m3, er_arduino.
- Rendered check: Chapter 2 about 12.5 pages, Appendix A about 5 pages.
