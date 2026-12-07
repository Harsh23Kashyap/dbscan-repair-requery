# Feasibility

Checked 2026-12-02 on an Apple silicon laptop (Darwin 25.6.0, CPU only).

## Tools

| Tool | Version | Source |
|---|---|---|
| uv | 0.11.31 | Homebrew |
| CPython | 3.12.13 | uv-managed interpreter |
| numpy | 2.2.6 | PyPI wheel, pinned in environment/pyproject.toml and environment/uv.lock |
| scipy | 1.16.3 | PyPI wheel |
| scikit-learn | 1.7.2 | PyPI wheel |
| pytest | 9.0.2 | PyPI wheel |

Install commands run, from `environment/`:

```
uv lock --python 3.12
uv sync --python 3.12
```

No compiler, no Cython and no code from the original repository are needed. The repository has no license, so its code is not imported; src/lafrepro.py reimplements the mechanism from the paper's Algorithms 1 to 3.

## Pinned inputs

| File | Origin | sha256 |
|---|---|---|
| private/laf-code/ds/MS_50k.test.npy | github.com/wyfunique/LAF-DBSCAN @ 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a | f8d31ed9af64925abcf977011237bbd2c152240dee0bf7790bc128fa9f6edf0c |
| private/laf-code/prediction/MS_50k_eps_0.55_tau_5.output | same commit | f69307837c1b08f081a9ae89ac74b4ecbd739dbccf3702f2ba7a6a8dee3aaae8 |

Both are plain .npy arrays (loaded with `allow_pickle=False`) and stay in private/ because the repository states no license. Every runner checks both hashes before it starts.

## Preflight

- Data: 10,740 by 768 float32; every row has unit length (norms 0.99999990 to 1.00000010), so cosine eps 0.55 equals Euclidean eps 1.04881 (Equation 1).
- Predictions: 10,740 by 2 float32; column 2 is all zeros, as the README says; predicted counts range from 1.78 to 103.24 (median 5.27). At alpha 1.5 (threshold 7.5), 7,956 points are predicted non-core.
- Tests: `environment/.venv/bin/python -m pytest -q tests` passed 13 of 13 (neighbor search against direct distances, exact DBSCAN against scikit-learn's DBSCAN on core and noise sets, LAF with exact counts equal to exact DBSCAN, the repair and re-query cases, split rules, seal and overwrite refusal, and the extension's evaluation code end to end on synthetic data).
- Cost: one full run (neighbors, exact DBSCAN, three LAF passes, the development check) took 3.8 s wall time. Memory was not measured. The package takes 225 MB on disk, of which 157 MB is the uv environment in environment/.venv.

## Not feasible here

Wall-clock speedups (the paper's numbers come from a 28-core workstation), retraining the estimator (no training split released) and the other four datasets (not released).
