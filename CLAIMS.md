# Claims

Every sentence and number meant for the site or the email, with its evidence label and the files behind it. The machine-readable copy is claims.json; ids match. Labels: "clean rerun" means actual local execution that a clean rerun from a fresh copy of the sealed files matched with 0 differences (results/rerun.json). Claims C1 to C10 and C18 are also covered by the separately implemented local validation (results/extension-validation.json, 40 of 40 checks), except the budget-matched pool ARI and AMI in C10, which the validator could not rebuild because those labels were not saved.

## Primary result

- C1 (clean rerun). Re-running the range queries of the points that LAF-DBSCAN's repair step flags recovered 2 of 614 lost points in the evaluation pool of the released MS-50k test split, a recovery share of 0.0033. Evidence: results/extension/extension.json (primary), results/extension-validation.json, results/rerun.json.
- C2 (separately implemented local validation). A lost point is one that exact DBSCAN puts in a cluster and LAF-DBSCAN leaves as noise; the pool is a census of 5,784 units and 7,277 points in 142 exact clusters. Evidence: results/extension/extension.json, results/baseline/baseline.json (split), validation checks on the split.
- C3 (clean rerun). The sealed thresholds count a share of at least 0.20 as useful and a share under 0.05 as no useful effect, so the result is no useful effect. Evidence: PROTOCOL.md, results/freeze.json, results/extension/extension.json (category).
- C4 (clean rerun). The extension spent 34 extra range queries, 0.43% of the 7,956 queries the control skips. Evidence: results/extension/extension.json (costs).
- C5 (clean rerun). Both recovered points were labeled by one of the 29 initially flagged points; the 5 points flagged during the chain recovered 0 points. Evidence: results/extension/extension.json (mechanism_check, costs).
- C6 (clean rerun). 0 exact noise points in the pool joined a cluster. Evidence: results/extension/extension.json (secondary).
- C7 (clean rerun). Removing any one of the 106 units that hold lost points leaves the category unchanged (share 0.0016 to 0.0034), and the delete-a-group jackknife SE over 20 groups is 0.0023. Evidence: results/extension/extension.json (leave_one_unit_out, recovery_share_jackknife_se).

## Control

- C8 (clean rerun). Pool ARI against exact DBSCAN is 0.6932 for the control and 0.6943 for the extension, a tie inside the sealed margin of plus or minus 0.02; pool AMI is 0.6759 and 0.6772. Evidence: results/extension/extension.json (pool_control, pool_extension), PROTOCOL.md.
- C9 (clean rerun). On the full split of 10,740 points, ARI is 0.7581 for the control and 0.7601 for the extension, and AMI is 0.7043 and 0.7060. Evidence: results/extension/extension.json (full_split_control, full_split_extension).
- C10 (clean rerun). A budget-matched control at alpha 1.488 skips 7,922 queries and recovers 15 of the same 614 lost points, a share of 0.0244, with pool ARI 0.7015 and pool AMI 0.6841. Evidence: results/extension/extension.json (budget_matched_control), results/rerun.json. The validator rebuilt the alpha and the 15 recovered points, not the ARI and AMI.

## Baseline

- C11 (actual local execution). Our reimplementation gives 183 exact DBSCAN clusters (Table 2: 183) and LAF-DBSCAN ARI 0.75815 and AMI 0.70429 at alpha 1.5 (Table 5: 0.7581 and 0.7043). Evidence: results/baseline/baseline.json, BASELINE_FIDELITY.md.
- C12 (actual local execution). The exact DBSCAN noise ratio is 0.65503 (7,035 of 10,740 points) against 0.65 in Table 2, one point outside the band of 0.645 to 0.655 written before the run. Evidence: results/baseline/baseline.json, BASELINE_FIDELITY.md.
- C13 (actual local execution). At alpha 1.5 on the full split, LAF-DBSCAN skips 7,956 of 10,740 range queries (74.1%) and 610 of 1,896 true core points, and the repair step flags 29 of those 610. Evidence: results/baseline/baseline.json, validation progress-log check.

## Checks on the result

- C14 (separately implemented local validation). A separately written validator passed 40 of 40 checks and rejected 7 of 7 planted corruptions. Evidence: results/extension-validation.json.
- C15 (clean rerun). A clean rerun from a fresh copy of the sealed files matched on 354 fields plus the labels and progress events, with 0 differences. Evidence: results/rerun.json.

## Setting and limits

- C16 (released-output replay). Setting: eps 0.55 cosine, tau 5 and alpha 1.5, replaying the estimator predictions released with the code; nothing was trained. Evidence: PROTOCOL.md, SOURCES.md.
- C17 (locally frozen). The census has no sampling error on this split; read as a sample from a wider population of clusters, only effects of about 0.15 or more in the share would be resolvable, so the result makes no general claim. Evidence: PROTOCOL.md (Analysis plan), results/baseline/power-check.json.
- C18 (clean rerun). Only 2 points are discordant between control and extension, under the floor of 10, so no sign test is reported. Evidence: results/extension/extension.json (discordant_points, discordant_floor_met).
- C19 (released-output replay). Paper: LAF by Yifan Wang and Daisy Zhe Wang, EDBT 2023, arXiv 2302.03136v1; code and data from github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a. Evidence: SOURCES.md.

## Not to cite

- The sign_test_one_sided_p field in results/extension/extension.json (2 discordant points, under the floor of 10).
- Any wall-clock speed figure: cost here is counted in range queries only.
