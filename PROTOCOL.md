# Protocol: re-querying flagged false negatives in LAF-DBSCAN

## Status at registration

UNRUN; locally frozen on 2026-12-02 by `prt seal` (results/freeze.json). The baseline and both development-slice checks ran before the seal (BASELINE_FIDELITY.md, results/baseline/, results/exposure-ledger.md). The extension has run only on synthetic test data.

## Question

On the released MS-50k test split, how much of LAF-DBSCAN's quality loss comes from the neighborhoods of the skipped core points that its own repair step already flags, and how much can be won back by running only those points' range queries?

## Hypothesis

A flagged point has at least tau confirmed core neighbors plus itself, so it is a true core point, yet LAF-DBSCAN never runs its range query: points that only it reaches stay noise, and the skipped core points next to it never gain the partial neighbor that would flag them. Re-querying flagged points, and repeating while new points cross tau, recovers those points. The development slice points to a small effect: 5 of its 227 lost points lie within eps of an initially flagged point, and the repair flags 29 of the 610 skipped true core points in the full split. The expected result is therefore "no useful effect" unless chains of newly flagged points reach much further than the first round.

## Data

The MS-50k test split released in github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a (10,740 unit vectors, 768 dimensions, sha256 f8d31ed9...6edf0c) and the estimator's predicted neighbor counts for it at cosine eps 0.55 (column 1 of MS_50k_eps_0.55_tau_5.output, sha256 f6930783...aaae8). Both stay in private/ (no license). The predictions are a released-output replay; nothing is trained.

## Evaluation cohort

- Units: one unit per exact DBSCAN cluster (keyed by its smallest point index) and one per exact noise point, 7,218 units in all.
- Rule, fixed now: a unit belongs to the development slice when the first 16 hex digits of sha256("laf-ms50k-split-v1:" + key), read as an integer, are 0 mod 5. The development slice (1,434 units, 3,463 points) was used before the seal. Every other unit is in the evaluation pool (5,784 units, 7,277 points, 142 exact clusters).
- Cohort: the whole evaluation pool, as a census. No step on the ladder (0.25, 0.5, 0.75 or 1.0 of the pool) clears a sampling-based precision floor (Analysis plan), so the claim is limited to this split and uses every pool cluster.
- DBSCAN always runs on all 10,740 points, because a point's density depends on every other point; the endpoint counts only cohort points.

## Methods

- Reference: exact DBSCAN, eps 0.55 cosine (Euclidean 1.04881), tau (minPts) 5 with the point itself counted, border points kept by the first cluster that reaches them.
- Control: LAF-DBSCAN at alpha 1.5 as in the released code path. Points with predicted count at least 7.5 are double-checked with the kNN core test; only confirmed cores run range queries; the repair step merges the clusters around every skipped point with at least 5 confirmed core neighbors.
- Extension: the control's output, then for each flagged point in index order: run its range query, mark it core, union its cluster with the clusters of core neighbors, give noise neighbors its cluster, and add one partial neighbor to each skipped neighbor; a skipped neighbor that reaches 5 is flagged and queued. Stop when the queue is empty.
- Code: src/lafrepro.py and scripts/run_extension.py, run as `cd <toolkit> && python3 -m prt heavy -- environment/.venv/bin/python scripts/run_extension.py` from the package (absolute paths on the original laptop). The runner refuses to start if the seal is missing or broken and refuses to overwrite any earlier output.

## Control

The primary control is LAF-DBSCAN with the same predictions, alpha 1.5 and the paper's repair step: the method as published, given the same information as the extension. Because the extension spends extra range queries, a budget-matched control is also run: LAF-DBSCAN at the alpha on the grid 1.000 to 1.500 (step 0.001) whose skipped-query count is closest to the control's 7,956 minus the extension's extra queries. It spends about the same number of queries by lowering the threshold instead of targeting flagged points.

## Primary endpoint

Recovery share: among cohort points that exact DBSCAN puts in a cluster and the control labels noise (lost points), the share the extension puts in a cluster. Targets: useful if the share is at least 0.20 and extra range queries are at most 10% of the control's skipped queries; no useful effect if the share is under 0.05; partial in between; failure if any exact noise point in the cohort joins a cluster or extra queries exceed 50% of skipped queries.

## Analysis plan

- Discriminating-power check, development slice, before the seal. First design: ARI on held-out units with a 95% half-width floor of 0.02. The paper's speed-quality ordering shows on the development slice (ARI 0.806, 0.611, 0.520 at alpha 1.0, 1.5, 2.0; skipped queries 4,870, 7,956, 8,711), and the 1.0 to 1.5 step is resolved (difference 0.195, jackknife SE 0.078), but the 1.5 to 2.0 step is not (0.091, SE 0.075). Projected half-width for the whole pool was 0.076, so that design could not resolve its endpoint and was dropped. Second check, for the recovery share: lost points concentrate in few clusters (227 lost points in 28 development units, Kish effective count 2.9, design effect 4.9 from a control-only proxy), and the projected worst-case half-width under unit resampling is 0.077 for the whole pool, above a 0.05 floor. Decision: a census of the whole pool, with the claim restricted to this split.
- Independent unit: the exact DBSCAN cluster; exact noise points are single-point units. Outcomes are clustered within exact clusters.
- Minimum detectable effect and sample size: none at the decision, because the census has no sampling error. Read as a sample from a wider population of clusters, only effects of about 0.15 or more in the share would be resolvable; that limit is reported with the result.
- Discordant-pair floor: per point, control and extension either agree with exact DBSCAN on noise status or not. By the mechanism only one direction is possible (the extension never removes a point from a cluster). A one-sided sign test on discordant points is reported only with at least 10 discordant points, and only as a description, since points are not independent.
- Equivalence margin for a tie: a recovery share under 0.05 counts as no useful effect; for ARI on the cohort, a change inside plus or minus 0.02 counts as a tie.
- Method: one deterministic run; counts and shares computed directly.
- Seeds: none needed. The split uses the sha256 rule above; jackknife groups are (hash div 5) mod 20.
- Inconclusive or fragile: if removing any single cohort unit that holds lost points changes the category, the result is reported as fragile next to the category, and no general claim is made.

## Secondary measures

- Mechanism check: recovered points split into those labeled by an initially flagged point and those labeled by a point flagged during the chain.
- ARI and AMI against exact DBSCAN for control and extension, on the cohort and on the full split.
- Extra range queries, extra over skipped, initially flagged, flagged in the chain.
- Budget-matched control: its alpha, skipped queries, share of the same lost points it recovers, and cohort ARI and AMI.
- Delete-a-group jackknife SE of the recovery share (20 groups of cohort units), leave-one-unit-out shares, discordant count and the descriptive sign test.

## Costs

The baseline (neighbors, exact DBSCAN, three LAF passes and the development check) took 3.8 s wall time on this laptop. The extension run does one neighbor pass, exact DBSCAN, the control, the extension and up to 501 threshold counts plus one budget-matched LAF pass, expected under one minute. Cost is reported as range-query counts, not seconds.

## Rerun tolerance

The run is deterministic. A clean rerun must reproduce lost points, recovered points, extra queries, the budget-matched alpha and both categories exactly, and every ARI and AMI to within 1e-9.

## Failure handling

If the run exits non-zero or times out (1,800 s), the receipt, progress log and results/extension-run.json (with failure_kept true) are kept as they are. A fix is written up as AMENDMENT-1.md and run into a new results directory; no earlier output is overwritten or deleted. An input hash mismatch or a broken seal stops the run before any computation.

## Validation scope

The result covers one dataset (the MS-50k test split), one setting (eps 0.55, tau 5, alpha 1.5) and one set of released predictions. It does not cover the other four datasets, other estimators, other alpha values for the extension, or wall-clock time. Exact DBSCAN is the reference, as in the paper; no external labels are used.

## Unrun

- The extension run: `cd /path/to/toolkit && python3 -m prt heavy -- <package>/environment/.venv/bin/python <package>/scripts/run_extension.py`
- A clean rerun into a fresh copy of the package, compared under the rerun tolerance above.
- Candidates 2 (oracle replay) and 3 (budgeted alpha) from IDEAS.md.
