# Ideas

## Candidates

1. Re-query detected false negatives (chosen). After LAF-DBSCAN's repair step, run the range query of each skipped point that at least tau executed queries reached, treat it as core, label the noise points it reaches, and repeat while the new queries push more skipped points over tau. Cost: one range query per flagged point.
2. Oracle replay. Replace the predicted counts with exact neighbor counts at the same alpha. The ARI gap between oracle and learned predictions splits the loss into estimator error and the alpha margin itself. A diagnostic, not a method.
3. Budgeted alpha. Pick alpha so that a fixed share of range queries is skipped, using a development slice, instead of a grid search with no stated split. Tests whether a query budget transfers across held-out points.

## Novelty check

Not searched (quick depth). The closest paper met in the reading is the LAF paper itself: its Algorithm 3 detects the same false negatives but only merges the clusters around them and never runs their range queries. DBSCAN++ (used by the paper as a baseline) is the closest other method met; it skips range queries by sampling and has no repair step for the skipped points.

## Chosen hypothesis

Candidate 1. Mechanism: a flagged point has at least tau confirmed core neighbors plus itself, so it is a true core point. Exact DBSCAN would label every point within eps of it as part of its cluster; LAF-DBSCAN labels none of the points that only it reaches. Running its query recovers those points, and each recovered core adds one partial neighbor to the skipped points around it, which can flag further points in the chain.

Outcomes that can be told apart (lost point: a member of an exact DBSCAN cluster that LAF-DBSCAN leaves as noise):

- If the loss sits mainly in the neighborhoods of flagged points, the extension puts at least 20% of the lost points in the evaluation pool back into a cluster, and most of them are reached by the initially flagged points.
- If the loss sits mainly in skipped core points that fewer than tau executed queries reach, the share stays under 5%. The development slice leans this way: 5 of its 227 lost points lie within eps of a flagged point, and the repair flags 29 of the 610 skipped core points in the full split.
- If chains matter, most recovered points are reached by points flagged only after an earlier re-query.
- If re-queried points attach exact noise points to clusters, the mechanism is wrong (a flagged point is a true core, so this should not happen) and the run counts as a failure.
