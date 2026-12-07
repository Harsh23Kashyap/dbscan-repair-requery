# scripts

- common.py: input paths, input sha256 values and shared helpers.
- run_baseline.py: exact DBSCAN and LAF-DBSCAN at alpha 1.5, written to results/baseline/.
- dev_power_check.py: the pre-seal check of discriminating power on the development slice.
- run_extension.py: the sealed extension run, written to results/extension/. Refuses to start if a sealed file changed and refuses to overwrite results.
