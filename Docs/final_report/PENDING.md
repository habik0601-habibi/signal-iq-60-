# Items for the authors to confirm before submission

## Placeholders still in the report
1. **Chapter 8, Plagiarism Report:** attach the Turnitin report from the library staff and replace the placeholder sentence with the processing date and similarity index.

## Please confirm (these are my assumptions or inferences)
2. **Roll-number format** `CIIT/SP23-BAI-055/ISB` and `CIIT/SP23-BAI-034/ISB` (matches the SRS and the reference report).
3. **Work split** in Section 1.7 (proposed from the code structure; confirmed in chat, but it must match what each of you can explain in the viva).
4. **Course titles** in Section 1.11 are typical BS AI subject names; replace with your exact course titles.
5. **Reasons** for the changed timings (10/60/3/1 s instead of the SRS 15/90/3 s) and for the YOLO confidence 0.40 are not recorded anywhere; Chapter 2 says only that they are configuration values. Add the real reason if you have one.
6. **Repository:** the project folder is not a Git repository; Chapter 2 (CON-8) says the repository location is confirmed separately.
7. **Browser name and version** used for the screenshots is not recorded.
8. **Reference list:** 31 entries, all checked online by the helper. Entry [2] (Sutton and Barto) was only partly verified, entry [28] is a Transport for NSW standard marked superseded (the entry says so), and the Safe City website could not be opened. Please spot-check a few DOIs. Several references in your earlier SRS (its [6], [8], [9], [10] and the venue of [7]) could not be matched to real publications and were not reused.
9. **Screenshots** in Section 4.5 were taken before two small fixes (looped-clip zero reading, override countdown). The fixes are covered by automated tests; retake the shadow-mode and override screenshots if you want them to show the fixed behaviour.

## Not measured (stated as such in the report)
- Detector accuracy on local footage (no labelled data); training on measured single-junction demand; any real-road result; dashboard load time; usability study; Arduino firmware on a real board (Planned (FYP-II)).

## Known limitations noted during testing (not fixed)
- `PhaseExecutor.preempt` leaves its flag set until the next green is granted (the edge code does not trigger the case).
- The dashboard digital twin draws random vehicle dots; it is not driven by measured counts.
- Chapter 2 and Appendix A were condensed for length; the full earlier versions are in `drafts/_backup/`.
