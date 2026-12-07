# UI spec: LAF-DBSCAN repair study site

Written before any site code.

## Audience and job

Readers who know clustering, among them the paper's authors. In one visit the page must show three things: what LAF-DBSCAN does and how close our reimplementation came to the paper's MS-50k numbers; what our extension tried (running the range queries of the points the repair step flags) and how little it recovered; and a run sheet where a reader picks a run, reads its evidence, compares it with another run and exports the comparison.

## Direction

- Product: an independent study of one learned DBSCAN accelerator, for database and clustering researchers.
- Character: exact, sparse, a little archival.
- World: angular distance on the unit sphere. Cosine eps is an angle, so a range query is a ring of fixed angular radius around a point. The page reads like a printed plate of points and rings.
- Moment: the plate figure on the first screen (a schematic neighborhood) and the one measured chart (recovery share against the sealed thresholds).
- Signature: range-query rings. A solid ring marks a range query that ran; a dashed ring marks one the estimator skipped. It appears in the plate, in the walkthrough and as the marker on run choices, nowhere else.

## Type pairing

Optima for headings (400 and 500, sentence case), Avenir Next for text, controls and figures with `font-variant-numeric: tabular-nums`. No mono data labels. Fallbacks: Candara, Segoe UI, system sans. Scale: 14, 16, 20, 25, 32, 40 px; body line height 1.6, headings 1.15.

## Palette with contrast

Cool paper, blue-black ink, one red-ochre accent (registered #7e5650). Measured by `prt contrast` on `palette.json` (26 of 26 pairs pass):

| Role | Light | Dark | Lowest ratio |
|---|---|---|---|
| Paper (page) | #f4f6f8 | #131a24 | |
| Plate (raised) | #ffffff | #1a2330 | |
| Ink text | #1b2330 | #e6eaf0 | 13.11 |
| Secondary text | #3f4a5c | #c1c9d6 | 8.26 |
| Muted text | #556073 | #9da8b8 | 5.86 |
| Accent text and selected run | #7e5650 | #dcaea4 | 5.81 |
| Control borders | #6b7486 | #7d889a | 4.34 (needs 3) |
| Chart bars, rings | #4f5a6d | #9da8b8 | 6.58 |

Hairlines are ink at 10% and carry no meaning. The accent marks only the selected run, the extension bar in the chart and the flagged point in the plate.

## Spacing

4 px grid: 4, 8, 12, 16, 24, 32, 48, 64. Plates pad 24; sections are 64 apart; headings sit 8 above their content. Radius 8 on controls, 12 on plates. Reading measure 68ch.

## Layout archetype

Angle-plate split. First screen: question, finding with its denominator, the budget-matched control and one action on the left; the plate figure on the right. Then two halves in order: the paper (method in plain terms, reproduction table) and our work (extension, the measured chart, the run sheet). Methods and limits, evidence, sources and licenses sit in disclosures. Single column under 56rem. Every heading names its own setting: full split of 10,740 points or the evaluation pool of 7,277 points.

## Signature visualisation

A schematic plate: one neighborhood of points with solid and dashed rings, one skipped core point that five executed queries reach (the repair flags it, drawn in the accent) and the points only its query would reach. Labelled as a schematic, not data. The measured chart is separate and drawn from `data.json`.

## Control states

Run choices are radio groups (selected: accent fill with a solid ring marker; idle: plate with a dashed ring; hover: paper step; focus: 3 px ink outline; disabled: not used). Buttons: Export, Play, Pause, Reset and Retry, all 44 px high. Loading: a status line with `aria-busy`. Error: an explained message with Retry. Preferences (the two chosen runs) are saved under one key and fall back to defaults if storage is denied or corrupt.

## Motion

One finite walkthrough of the method in four steps, started by the reader, pausable, reset to the start, paused when the tab is hidden. Under reduced motion the Play control is hidden and all four steps show at once. No entrance animation, no looping motion. Transitions: colour and background, 120 ms ease-out.

## Copy tone

Plain and specific, every number from `claims.json` with its denominator, labels in sentence case without trailing periods, no exclamation marks, no hype. The weak result is stated as measured; the paper's result is stated as the paper states it.

## References used

1. Unslop by Damir Sokolovsky (SKILL.md and references/signs.md, CC BY 4.0, commit 620163e): quiet chrome with one accent, one main chart with neutral bars and one highlighted series, sentence case, no stat-card decoration. Credited in THIRD_PARTY_NOTICES.md.
2. The /ui skill's design-thinking section: write a token plan and a signature before code, avoid the five default looks (this is why the page uses cool paper and a humanist sans instead of cream paper, a high-contrast serif and terracotta).
3. The site starter's base.css notes: `.pair-list` and `.stack-grid` for facts and rows so 200% and 250% text stacks instead of squeezing a column.
4. FINDINGS.md and claims.json of this study: the order of the page and every figure on it.
