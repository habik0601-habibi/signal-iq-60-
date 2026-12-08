# Writers' guide (read fully before drafting)

You are drafting part of the Signal-IQ final-year-project report (COMSATS University Islamabad, BS Artificial Intelligence, 60% milestone). The report is assembled by a script from your Markdown draft, so follow the format exactly.

## Ground truth and honesty rules
1. Sources of facts, in this priority: the code under `D:\Signal-IQ FYP_Antigravity\signal_iq\` (read it when you need exact names or values), `Docs\final_report\project_facts.md`, `srs_status_matrix.md`, `outline.md` (the approved plan; follow its decisions D1-D8 and the work split), then `benchmarks\BENCHMARKS.md` / `results.json` (measured), `signal_iq\results\*` (training and evaluation).
2. **Never invent a number.** Every figure (wait times, latency, counts, test results, line counts, versions) must come from those sources. If a number does not exist, write `[PENDING: what is missing]` in the text and list it in your pending file.
3. Tag every feature/requirement with exactly one status in brackets: `(Implemented)`, `(Partially implemented: <what is missing>)`, `(Planned (FYP-II))`, `(Future work)` or `(Out of scope)`. The Arduino hardware is Planned (FYP-II). The SRS items marked Future work in the status matrix go to future work; do not describe them as built.
4. Results are stated honestly: RL beats fixed-time by 31-87 % and ties the rule-based controller within 2 %. Never say RL "outperforms" the rule-based controller. Training used synthetic profiles; footage is real Islamabad Safe City footage from different intersections and is used only for shadow-mode demonstration and speed tests. Evaluation is simulation only; recorded footage cannot respond to the agent's decisions.
5. Where the SRS and the code differ, the code wins; explain the change briefly where it matters (change control).
6. Write originally. Do not copy sentences from the SRS, the IntelliGate report or the template examples (the report goes through Turnitin). The IntelliGate report is a structure/style reference only. Do not reproduce template example text (cafeteria, appointment system, etc.).
7. British spelling (optimise, behaviour, programme). Plain, formal, concise academic English. No marketing words ("seamless", "cutting-edge", "robust" without evidence, "revolutionary"). Short paragraphs. Define each abbreviation at first use.
8. Names: Habibullah Khan Tareen (CIIT/SP23-BAI-055/ISB), Muhammad Laraib Afridi (CIIT/SP23-BAI-034/ISB), supervisor Dr. Mariam Akbar. No co-supervisor.
9. Do not put source code in the body. Use pseudocode blocks only (Chapter 4) and tables.

## Markup (strict)
Each draft is one UTF-8 Markdown file in `Docs\final_report\drafts\`. Allowed constructs only:

- Headings: `# ` = template Heading 1 (a chapter or appendix), `## ` = Heading 2, `### ` = Heading 3, `#### ` = Heading 4. **Write the number in the heading text** exactly as in the outline, e.g. `## 1.5 Objectives of the Proposed System`, `### 1.6.1 Limitations/Constraints`; the builder strips it and applies the template's own numbering. Chapter headings: `# Chapter 2: Requirement Analysis`. Appendix headings: `# Appendix A`, then `## Context Diagram` etc. (no numbers).
- Paragraphs: plain text separated by blank lines. Inline: `**bold**`, `*italic*`. No other inline markup, no HTML, no footnotes.
- Bullets: lines starting `- ` (nest with two spaces). Numbered: `1. `.
- Tables: a caption line, then a pipe table. Caption line format: `Table [id=short_id]: Caption text` immediately before the table. The first row is the header. Keep cell text short; no line breaks inside cells; use `;` to separate items. Maximum 6 columns.
  ```
  Table [id=tools]: Tools and technologies used in Signal-IQ
  | Tool | Purpose | Rationale |
  |---|---|---|
  | SUMO 1.27.1 | Traffic simulation | ... |
  ```
- Figures: `Figure [id=short_id] file=diagrams/fig_x.png width=14: Caption text` on its own line. Files are relative to `Docs\final_report\`. Use only files that exist (check `diagrams\MANIFEST.md` and `screenshots\MANIFEST.md`; if a file you want is missing, still reference the planned name from the outline and add it to your pending file).
- Pseudocode: a fenced block opened by ```` ```pseudo name=SafePhaseTransition type=Business-rule ```` and closed by ```` ``` ````, then inside: `Input: ...`, `Output: ...`, then numbered lines `1: procedure ...`. Use two-space indentation for nesting.
- Cross references: write `@tbl:short_id` and `@fig:short_id` in the text; the builder replaces them with the final numbers. Refer to sections by plain number ("Section 4.2") only for sections in the approved outline.
- Page break: a line containing only `---pagebreak---` (use sparingly; the builder already breaks before each chapter).
- Do not write a table of contents, list of figures, headers, or page numbers.

## Page budget and quality
Aim for the page counts in the outline (about 450 words of body text per page without figures/tables). Tables and figures add length. Every figure and table must be introduced in the text before it appears and interpreted after it (what it shows, key elements). No filler. After drafting, re-read your draft once for: invented numbers, wrong status tags, copied phrasing, wrong cross-reference ids, missing introductions of figures/tables.

## Pending file
List every `[PENDING: ...]` you used, and every figure file you referenced that does not yet exist, in `drafts\pending_<yourpart>.md` (one bullet each, with where it is used).

## Deliverable and reply
Write your draft file(s) as named in your task. Final reply (under 200 words): files written, word count estimate, figure/table ids defined, pending items, anything in the code that contradicted the plan.
