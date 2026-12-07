# Gap: LAF-DBSCAN (Wang and Wang, EDBT 2023, arXiv 2302.03136v1)

## Demonstrated

LAF-DBSCAN skips the range query of every point whose predicted neighbor count is below alpha times tau, then repairs the clusters around skipped points that at least tau executed range queries reached (Algorithms 1 to 3). On the MS-50k test split (10,740 passage embeddings, 768 dimensions, unit length) at eps 0.55 cosine and tau 5, with alpha 1.5 (Table 1), Table 5 reports ARI 0.7581 and AMI 0.7043 against exact DBSCAN. Table 2 gives exact DBSCAN on MS-50k at (0.55, 5) a noise ratio of 0.65 and 183 clusters. The speed claims (up to 2.9x over DBSCAN) are wall-clock times on a 28-core workstation. Assumptions: cosine distance on unit vectors, an RMI estimator trained on the 80% training split, and alpha set per dataset by grid search.

## Reproducible here

The quality result on MS-50k at (0.55, 5) with alpha 1.5. The repository ships the exact test split and the estimator's predicted neighbor counts for it, so exact DBSCAN and LAF-DBSCAN can be rerun with a numpy and scikit-learn reimplementation, replaying the released predictions. Not reproducible here: wall-clock speedups (other hardware), estimator training (the training split is not shipped), and the MS-100k, MS-150k, NYT-150k and Glove-150k results (data not shipped).

## Weakness

The paper never separates the two sources of quality loss: points the estimator wrongly skips, and what the repair step leaves broken. The repair detects a skipped point as a false negative when at least tau executed range queries reached it, then merges the clusters around it, but it never runs that point's own range query. Points that only the detected point reaches stay noise, and a chain of skipped core points is not followed past its first link. The paper reports false-negative counts only for the 150k datasets at (0.5, 3) and none for MS-50k. Alpha comes from a grid search whose split is not named.

## Prior work

Within the paper, Algorithm 3 merges the clusters next to a detected false negative without querying it, and LAF-DBSCAN++ applies the same skip rule to DBSCAN++, which runs range queries for a sample of points. No later work was searched (quick depth). Of the papers met in the reading, DBSCAN++ is the closest: it also leaves most range queries unrun, but chooses which ones by sampling, not by a learned count.

## Outcomes

The test is a bounded repair: run the skipped range query only for points the repair step already flags, repeat until no new point is flagged, and compare with LAF-DBSCAN on the evaluation pool. The endpoint is the share of lost points (members of an exact DBSCAN cluster that LAF-DBSCAN leaves as noise) that the repair puts back into a cluster. A held-out ARI comparison was the first design; the development-slice check showed it could not be resolved, so it was replaced before the seal (PROTOCOL.md, Analysis plan).

- Useful: the share is at least 0.20 while the extra range queries stay at or under 10% of the skipped ones.
- No useful effect: the share is under 0.05, which would place the remaining loss in false negatives the repair never flags.
- Partial: anything in between.
- Failure: an exact noise point joins a cluster, or the extra queries exceed 50% of the skipped ones, which would remove the speed reason for LAF.
