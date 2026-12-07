# Findings

LAF-DBSCAN speeds up DBSCAN by skipping the range query of every point that a learned estimator predicts to have fewer than alpha times tau neighbors, then merging the clusters around skipped points that at least tau executed queries reached. This study asks how much of its quality loss the points flagged by that repair step can win back.

Paper: LAF (Yifan Wang and Daisy Zhe Wang, EDBT 2023, arXiv 2302.03136v1). Data: the MS-50k test split and the estimator predictions released at github.com/wyfunique/LAF-DBSCAN, commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a. Setting: eps 0.55 cosine, tau 5, alpha 1.5. The predictions are a released-output replay; nothing was trained.

## Primary result

Re-running the range queries of the points that LAF-DBSCAN's repair step flags recovered 2 of 614 lost points in the evaluation pool, a recovery share of 0.0033. A lost point is one that exact DBSCAN puts in a cluster and LAF-DBSCAN leaves as noise. The pool is a census: 5,784 units, 7,277 points, 142 exact clusters.

The thresholds were sealed before the run: a share of at least 0.20 counts as useful, and a share under 0.05 counts as no useful effect. The result is no useful effect, and the 0.20 target was missed by a wide margin.

- Cost: 34 extra range queries (29 initially flagged points, 5 flagged during the chain), 0.43% of the 7,956 queries the control skips.
- Safety check: 0 exact noise points in the pool joined a cluster.
- Not fragile: removing any one of the 106 units that hold lost points leaves the category unchanged (share 0.0016 to 0.0034). Delete-a-group jackknife SE over 20 groups: 0.0023.
- Mechanism: both recovered points were labeled by one of the 29 initially flagged points. The 5 points flagged during the chain recovered 0 points, so chains did not reach further than the first round.

Evidence: actual local execution (exit 0). A separately implemented local validation, written from the raw outputs and PROTOCOL.md without importing the producer code, passed 40 of 40 checks and rejected 7 of 7 planted corruptions. A clean rerun from a fresh copy of the sealed files matched on 354 fields plus the labels and progress events, with 0 differences.

## Control

The control is LAF-DBSCAN at alpha 1.5 with the paper's repair step and the same predictions. By definition it leaves all 614 lost points as noise.

| Measure | Control | Extension |
|---|---|---|
| Lost points recovered, pool | 0 of 614 | 2 of 614 |
| ARI against exact DBSCAN, pool | 0.6932 | 0.6943 |
| AMI against exact DBSCAN, pool | 0.6759 | 0.6772 |
| ARI, full split (10,740 points) | 0.7581 | 0.7601 |
| AMI, full split | 0.7043 | 0.7060 |

The pool ARI change is a tie inside the sealed margin of plus or minus 0.02.

A budget-matched control spends about the same queries by lowering the threshold instead of targeting flagged points. At alpha 1.488 it skips 7,922 queries (target 7,922, which is 7,956 minus 34) and recovers 15 of the same 614 lost points, a share of 0.0244. Its pool ARI is 0.7015 and its pool AMI 0.6841. At this query budget, lowering alpha did better than re-querying flagged points on all three measures. The separate validator rebuilt its alpha and its 15 recovered points; its pool ARI and AMI come from the run and the clean rerun only, because its labels were not saved.

## Baseline reproduction

| Quantity | Paper | Ours | Inside the stated tolerance |
|---|---|---|---|
| Exact DBSCAN clusters (Table 2) | 183 | 183 | yes |
| Exact DBSCAN noise ratio (Table 2) | 0.65 | 0.65503 (7,035 of 10,740 points) | no, by one point |
| LAF-DBSCAN ARI, alpha 1.5 (Table 5) | 0.7581 | 0.75815 | yes |
| LAF-DBSCAN AMI, alpha 1.5 (Table 5) | 0.7043 | 0.70429 | yes |

Three of four quantities fall inside the tolerance written before the baseline ran, and both Table 5 scores match to the four printed decimals. The band for the noise ratio allowed at most 7,034 noise points. Our guess is that Table 2 truncates 0.6550 to 0.65; the paper does not say so.

Counts the paper does not report for MS-50k (alpha 1.5, full split): 7,956 of 10,740 range queries skipped (74.1%), and 610 of 1,896 true core points skipped. The repair step flags 29 of those 610.

## What failed

- The extension: a share of 0.0033 against a useful threshold of 0.20.
- The chain step: 5 newly flagged points, 0 recovered points.
- Two analysis designs, before the seal. Held-out ARI could not reach a 0.02 half-width (0.076 projected for the whole pool), and a sampled recovery share could not reach a 0.05 half-width (0.077 projected). The run became a census of the pool, with the claim limited to this split.
- The noise ratio band in the baseline, by one point (above).
- The first validator dry run failed 11 checks because it read the wrong column of the prediction file. The fix was in the validator only; the producer outputs were not touched.

## Limits

- One dataset, one setting (eps 0.55, tau 5, alpha 1.5) and one set of released predictions. The other four datasets, other estimators, other alpha values for the extension and wall-clock time are not covered. Cost is counted in range queries, not seconds.
- The census has no sampling error on this split. Read as a sample from a wider population of clusters, only effects of about 0.15 or more in the share would be resolvable, so the result makes no general claim.
- Lost points concentrate in a few exact clusters, and points within a cluster are not independent. Only 2 points are discordant between control and extension, under the floor of 10, so no sign test is reported.
- The code is our numpy reimplementation of Algorithms 1 to 3. The authors' code has no license and was not run. Our neighbors come from blocked float64 matrix products instead of a KDTree, and the repair merges use union-find.
- Exact DBSCAN is the reference, as in the paper. No external labels were used.

## Unrun

- A fresh reproduction in a rebuilt environment. The clean rerun reused environment/.venv. Commands, in a fresh copy of the sealed files: `cd environment && uv sync --python 3.12`, then from the package root `environment/.venv/bin/python scripts/run_extension.py`, started through the toolkit's heavy-job lock (`python3 -m prt heavy -- <command>`).
- Idea 2 from IDEAS.md (oracle replay with exact neighbor counts) and idea 3 (budgeted alpha). No script is written for either.
- Wall-clock timing and the other four datasets (their data is not shipped).
