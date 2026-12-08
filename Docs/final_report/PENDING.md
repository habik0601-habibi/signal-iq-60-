# Items for the authors to confirm before submission (final report, updated 2026-12-08)

## Placeholders still in the report
1. **Chapter 8, Plagiarism Report:** attach the Turnitin report from the library staff and replace the placeholder sentence with the processing date and similarity index.

## Please confirm (these are my assumptions or inferences)
2. **Roll-number format** `CIIT/SP23-BAI-055/ISB` and `CIIT/SP23-BAI-034/ISB` (matches the SRS and the reference report).
3. **Work split for the final-phase features** (Section 1.7 and the unit-test headings in Chapter 5). The report gives Muhammad Laraib Afridi M1 (now including fine-tuning, the BMD-45 evaluation and lane regions) and M8 (with Habibullah Khan Tareen for the live junction page, decision panel and controls); authentication, logging and analytics sit in M7 (joint). It must match what each of you can explain in the viva.
4. **Course titles** in Section 1.11 are typical BS AI subject names; replace them with your exact course titles.
5. **Reasons** for the changed timings (10/60/3/1 s instead of the SRS 15/90/3 s) and for the YOLO confidence 0.40 are not recorded anywhere; Chapter 2 says only that they are configuration values. Add the real reason if you have one.
6. **Repository:** CON-8 and Section 1.9 say the code is on GitHub but give no address. Decide whether to print the repository URL (it would have to be public or shared with the examiners).
7. **References:**
   - [33] BMD-45: the author list is given as "Sharma et al." because the full author initials could not be confirmed. Copy the exact author list and venue from the paper or the Hugging Face dataset card.
   - Spot-check the DOIs of the new entries [32] ByteTrack, [34] Mnih et al. 2015 and [35] Hester et al. (DQfD).
   - From the 60 % list: entry [2] (Sutton and Barto) was only partly verified, entry [28] is a Transport for NSW standard marked superseded (the entry says so), and the Safe City website could not be opened. Several references in the earlier SRS could not be matched to real publications and were not reused.
8. **Page count:** 94 PDF pages (13 front-matter pages plus 81 numbered pages), kept at this length by decision on 2026-12-08 (the 60 % report was 92).

## Screenshots
- The six `screenshots/final_*.png` images used in Chapter 4 and Appendix A were taken on 2026-12-08 from the running system (server, two SUMO edges, one footage edge, dashboard) in headless Microsoft Edge. See `screenshots/MANIFEST.md`.

## Not measured (stated as such in the report)
- Detector accuracy on labelled Islamabad footage (none exists); training on measured single-junction demand; any real-road result; dashboard load time; usability study; statistical significance of the RL vs rule-based differences.
- The Islamabad-style controller test (Table 4.x, eval_isb) used the previous PPO model on the right-hand network and was not repeated after the left-hand retraining (the report says so).

## Known limitations noted during testing (not fixed)
- `PhaseExecutor.preempt` leaves its flag set until the next green is granted (the edge code does not trigger the case).
- The digital twin on the intersection detail page draws animated vehicle markers, not measured counts (FR2.5, Partially implemented); the Live junction page draws the real SUMO vehicles.
- The stopped-vehicle test counts many slow or distant vehicles as stopped on free-flowing mid-block clips (Section 4.5.3).
- Earlier, fuller versions of Chapter 2 and Appendix A are in `drafts/_backup/`; the 60 % report is kept in `_60pct_version/`.
