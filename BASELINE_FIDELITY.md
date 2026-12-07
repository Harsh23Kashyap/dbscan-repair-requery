# Baseline fidelity

Reported, Ours and Tolerance were written on 2026-12-02 before the baseline ran. Verdict was added after the run.

## Reported

- Exact DBSCAN, MS-50k test split, eps 0.55 cosine, tau 5: noise ratio 0.65 and 183 clusters (Table 2, page 4 of arXiv 2302.03136v1). The table does not name the split; the reading assumed the test split, because every other result in the paper is on test splits.
- LAF-DBSCAN, same data and setting, alpha 1.5 (Table 1): ARI 0.7581 and AMI 0.7043 against exact DBSCAN (Table 5, page 5).
- The paper reports no MS-50k counts of skipped range queries or detected false negatives, so those are recorded here but have no target.

## Ours

- Data: the released MS-50k test split (10,740 by 768, float32, every row of unit length within 1e-7) and the released predicted neighbor counts (column 1 of the 10,740 by 2 prediction file), both from repository commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a and matching the sha256 values in SOURCES.md. The predictions are a released-output replay; nothing is retrained.
- Code: a separate numpy reimplementation of exact DBSCAN, the LAF-DBSCAN skip rule and the repair step (src/lafrepro.py). The original Cython code has no license and is not used or copied.
- Differences from the authors' code path: neighbors come from blocked float64 matrix products instead of a scikit-learn KDTree, with every pair whose squared distance lies within 1e-9 of eps squared recomputed as a direct float64 sum of squared differences. Cluster merges in the repair step use union-find instead of in-place relabeling; both give the same partition. ARI and AMI come from scikit-learn 1.7.2 with noise kept as label -1, as in the authors' notebook. The authors' scikit-learn version is not stated.
- Scope: the baseline runs on the whole released split, not a development slice, because Tables 2 and 5 describe the whole split and DBSCAN on a subset changes every point's density. This exposes the control's full-split score before the seal; results/exposure-ledger.md records it.

## Tolerance

- Noise ratio: rounds to 0.65 (between 0.645 and 0.655).
- Cluster count: 183 plus or minus 2, to allow core decisions that flip at the eps boundary in float arithmetic.
- LAF-DBSCAN ARI: 0.7581 plus or minus 0.01. AMI: 0.7043 plus or minus 0.01, a little wider in spirit because AMI normalization changed defaults across scikit-learn versions.
- Inside all four: reproduced. One or more outside: discrepancy, recorded with a decision on whether the extension can still use this pipeline.

## Verdict

Run on 2026-12-02 through `prt heavy` (actual local execution, 3.8 s wall time; receipt in results/baseline/receipt.json.gz, outputs in results/baseline/baseline.json and progress.jsonl). No pair needed the boundary recheck.

| Quantity | Reported | Ours | Tolerance | Inside |
|---|---|---|---|---|
| Exact DBSCAN clusters | 183 | 183 | 181 to 185 | yes |
| Exact DBSCAN noise ratio | 0.65 | 0.65503 (7,035 of 10,740 points) | 0.645 to 0.655 | no, by one point |
| LAF-DBSCAN ARI, alpha 1.5 | 0.7581 | 0.75815 | 0.7481 to 0.7681 | yes |
| LAF-DBSCAN AMI, alpha 1.5 | 0.7043 | 0.70429 | 0.6943 to 0.7143 | yes |

Three of four quantities are inside tolerance, and the two Table 5 scores match to all four printed decimals. The noise ratio misses the stated band by one point: the band allowed at most 7,034 noise points and we find 7,035. Table 2 most likely truncates 0.6550 to 0.65 instead of rounding it to 0.66; that is a guess, not something the paper states. Decision: the discrepancy is recorded and not hidden, and the pipeline is accepted for the extension, because the cluster count and both Table 5 scores agree to the printed precision.

Counts with no target in the paper (alpha 1.5, full split): 7,956 of 10,740 range queries skipped (74.1%); 1,896 true core points, of which 610 were skipped (estimator false negatives); the repair step flags 29 of those 610.
