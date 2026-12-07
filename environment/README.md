# Environment

Python 3.12 with numpy, scipy, scikit-learn and pytest at the versions pinned in `pyproject.toml` and locked in `uv.lock`. No compiler is needed.

## Fresh machine

1. Install uv (0.11 or later) from https://docs.astral.sh/uv/.
2. From this folder: `uv sync --python 3.12`. This creates `.venv/` from `uv.lock`.
3. Put the two input files under `private/laf-code/` exactly as below. They come from https://github.com/wyfunique/LAF-DBSCAN at commit 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a (`git clone https://github.com/wyfunique/LAF-DBSCAN private/laf-code` then `git -C private/laf-code checkout 7dd4f0dc7efb9ce2b24a7b1479a76ac180809e5a`):
   - `private/laf-code/ds/MS_50k.test.npy`, sha256 f8d31ed9af64925abcf977011237bbd2c152240dee0bf7790bc128fa9f6edf0c
   - `private/laf-code/prediction/MS_50k_eps_0.55_tau_5.output`, sha256 f69307837c1b08f081a9ae89ac74b4ecbd739dbccf3702f2ba7a6a8dee3aaae8
   The repository has no license, so these files are not redistributed with this package.
4. Check: `environment/.venv/bin/python -m pytest -q tests` from the package root.

## Runs

From the package root:

- Baseline fidelity: `environment/.venv/bin/python scripts/run_baseline.py`
- Extension (only after the seal in `results/freeze.json`): `environment/.venv/bin/python scripts/run_extension.py`

Both runners verify the input hashes, refuse to overwrite earlier results and keep a gzip receipt of the run. On the original laptop they were started through the toolkit's heavy-job lock (`python3 -m prt heavy -- <command>`).
