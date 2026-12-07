# Re-querying flagged points in LAF-DBSCAN

A small reproduction and one extension of LAF-DBSCAN (the LAF paper by Yifan Wang and Daisy Zhe Wang, EDBT 2023, arXiv 2302.03136v1).

LAF-DBSCAN skips the range query of every point that a learned estimator predicts to have fewer than alpha times tau neighbors, then repairs clusters around skipped points that at least tau executed queries reached. Skipping loses some true cluster members to noise.

## Question

How many of those lost points come back if we re-run the range queries of the points the repair step flags, and repeat for any point the new queries flag?

## Finding

On the released MS-50k test split (eps 0.55 cosine, tau 5, alpha 1.5), the re-query recovered 2 of 614 lost points in the evaluation pool, a recovery share of 0.0033. The target sealed before the run was 0.20, so the result is no useful effect. It cost 34 extra range queries, 0.43% of the 7,956 queries the control skips.

- Control (plain LAF-DBSCAN at alpha 1.5): 0 of 614 recovered; pool ARI 0.6932 against 0.6943 for the extension, a tie inside the sealed margin of 0.02.
- Budget-matched control (alpha lowered to 1.488, the same 34 extra queries): 15 of 614 recovered, pool ARI 0.7015 and AMI 0.6841, better than the extension on all three measures.
- Main limit: one split, one setting and one estimator's released predictions. Cost is counted in range queries, not seconds.

FINDINGS.md has the full numbers, and each claim is traced in CLAIMS.md and claims.json.

## What was reproduced, extended and measured

- Reproduced: exact DBSCAN gives 183 clusters (Table 2: 183); LAF-DBSCAN at alpha 1.5 gives ARI 0.75815 and AMI 0.70429 (Table 5: 0.7581 and 0.7043). The exact noise ratio, 0.65503, misses its stated band by one point (BASELINE_FIDELITY.md).
- Extended: the flagged-point re-query above, under the analysis plan sealed in PROTOCOL.md (results/freeze.json).
- Measured: lost points recovered, extra range queries, ARI and AMI against exact DBSCAN, and a budget-matched control.

## The application

website/ is a static page that walks through the four steps of the method on a schematic, plays back the comparison, shows the recovery counts as bars, keeps a run sheet in the browser and exports the comparison as JSON. website/tools/check_export.py checks an export against the published data.

## Install and run

Python 3.12 and uv 0.11 or later. The input files come from github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a and are not redistributed here; environment/README.md lists the paths and sha256 values.

```
cd environment && uv sync --python 3.12 && cd ..
environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
environment/.venv/bin/python scripts/run_baseline.py
environment/.venv/bin/python scripts/run_extension.py
environment/.venv/bin/python validate/validate_extension.py
environment/.venv/bin/python validate/compare_rerun.py <rerun package root> <started> <finished>
```

The runners verify input hashes and refuse to overwrite existing results, so run them in a fresh copy of the package. run_extension.py also refuses to start if a sealed file changed.

Site:

```
cd website && npm ci && npm run build && npm run check && npm run preview
```

## Evidence labels

- Baseline numbers: actual local execution.
- Extension results: actual local execution, then a clean rerun from a fresh copy of the sealed files (0 differences over 354 fields plus labels and progress events).
- Split facts and validator counts: separately implemented local validation (40 of 40 checks; 7 of 7 planted corruptions rejected).
- Site: locally QA checked (38 of 38 checks).
- A fresh reproduction in a rebuilt environment is unrun.

## Limits

- One dataset split, one setting and one set of released predictions; the other four datasets and other estimators are not covered.
- The evaluation pool is a census of this split, so it has no sampling error here and makes no claim about other data.
- Only 2 points differ between control and extension, so no sign test is reported.
- The code is a reimplementation; neighbor search uses blocked float64 matrix products rather than a KDTree.

## Licenses and credits

Our code is under the MIT license (LICENSE). The upstream repository has no license, so none of its code or data is copied here. See DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md.

Written with AI assistance and checked by the author. This project is not affiliated with or endorsed by the paper's authors or the University of Florida.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
