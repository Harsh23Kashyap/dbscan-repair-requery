# Substance

## What an expert learns

On the released MS-50k test split, almost none of LAF-DBSCAN's lost cluster members lie within eps of the points its repair step flags: re-querying the 29 flagged points and the 5 they lead to recovers 2 of 614 lost points, while spending the same 34 extra queries by lowering alpha from 1.5 to 1.488 recovers 15.

## Strongest objection

This is one split, one setting (eps 0.55, tau 5, alpha 1.5) and one estimator's released predictions. The paper reports false-negative counts only for the 150k datasets at (0.5, 3), not for this split, so whether flagged points sit closer to the loss there is untested, and a census of 142 clusters on one split gives no interval for other data. The flag rule was kept as the paper defines it (at least tau confirmed core neighbors); a looser rule was not tested.

## Auditor verdict

Accept (audited 2026-12-05). The primary result, 2 of 614 lost points recovered (share 0.0033, no useful effect against the sealed 0.20 target), traces to results/extension/extension.json, matched a clean rerun with 0 differences and was rebuilt by a separate validator (40 of 40 checks, 7 of 7 planted corruptions rejected). The budget-matched control (15 of 614 at the same 34 extra queries) is the strongest point an expert would take away. The result holds for one split and one setting only, as FINDINGS.md says.
