# Unslop review

Signs from Unslop by Damir Sokolovsky (references/signs.md, CC BY 4.0, commit 620163e), checked against qa/screenshots/desktop-home.png, tablet-text-200.png and phone-text-250.png (3 screenshots opened).

## Found and fixed

- Spacing, big empty gap: the first screen was held at full viewport height, which left a tall blank band under the hero on desktop. Removed the minimum height; the paper section now follows the hero at the normal section gap.
- Type, cramped heading: the question wrapped into five short lines at 18ch, splitting "LAF-DBSCAN's" across lines. Widened the heading measure to 22ch.
- Components, chart text squeezed at 250% text (QA run 1): the recovery chart was an SVG whose labels shrank with the drawing. Rebuilt it as an HTML list of bars that reflows, so labels, bars and values stack at large text.
- Layout, status line squeezed at 200% and 250% text (QA run 1): the loaded-state line was visually collapsed to 1 px. It now sits in the flow as one muted line.

## Checked and clear

- Surfaces and color: one neutral paper and plate, hairlines at 10% ink, no gradients, glows or blurs. The accent marks the selected run, the extension bar and the flagged point only.
- Type: headings at weight 500, sentence case, tabular figures, no uppercase tracked labels, no italic emphasis.
- Icons: none; the only glyphs are the ring markers, which carry the plate legend's meaning.
- Copy: no exclamation marks, no hype words, no trailing periods on buttons or labels; every figure carries its denominator and setting.
- Charts: one measured chart, neutral bars with one highlighted series and two dashed threshold rules.

## Not checked

- The 200% and 250% screenshots are very tall (14,985 and 32,877 px), so they were read at reduced scale; their layout was confirmed by the QA overflow and squeeze checks (38 of 38 passed), not by reading each line.
