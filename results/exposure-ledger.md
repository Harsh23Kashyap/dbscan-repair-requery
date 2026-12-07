# Exposure ledger

What was computed or seen before the seal, and on which points.

| Date | What | Points | Seen |
|---|---|---|---|
| 2026-12-02 | Exact DBSCAN labels (the reference) | all 10,740 | cluster count 183, noise ratio 0.65503 |
| 2026-12-02 | Control (LAF-DBSCAN, alpha 1.5), full split | all 10,740 | ARI 0.75815, AMI 0.70429; skipped queries 7,956; skipped true cores 610; flagged 29 |
| 2026-12-02 | Control at alpha 1.0 and 2.0, full split | all 10,740 | skipped queries and flagged counts only |
| 2026-12-02 | Control scores at alpha 1.0, 1.5, 2.0 | development slice only (1,434 units, 3,463 points) | ARI, AMI, paired jackknife SEs |
| 2026-12-02 | Lost points and their share within eps of a flagged point | development slice only | 227 lost points, 5 within eps of a flagged point |

Not computed before the seal: any score restricted to the evaluation pool, the number of lost points in the pool, and any output of the re-query extension on any data. The extension code ran only on synthetic data in tests/.

Exposure that could bias the design: the full-split control score includes the pool. It equals the paper's public Table 5 value, so it adds little beyond what the paper already reports. The 29 flagged points and 610 skipped true cores are full-split control counts; they informed the expectation in PROTOCOL.md that the effect could be small, which is stated there.
