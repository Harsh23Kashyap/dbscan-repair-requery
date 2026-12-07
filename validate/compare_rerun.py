"""Compare a clean rerun of the extension with the first run under the PROTOCOL.md rerun tolerance.

Counts, categories, alphas, shares and labels must match exactly; every ARI and AMI within 1e-9.
Timings ("t" in progress events) are excluded. Writes results/rerun.json and refuses to overwrite it.

Usage: environment/.venv/bin/python validate/compare_rerun.py <rerun package root> <started> <finished>
"""
import json
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parent.parent
TOL = 1e-9


def flatten(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from flatten(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from flatten(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def main():
    rerun_root = Path(sys.argv[1]).resolve()
    started, finished = sys.argv[2], sys.argv[3]
    a = dict(flatten(json.loads((PKG / "results/extension/extension.json").read_text())))
    b = dict(flatten(json.loads((rerun_root / "results/extension/extension.json").read_text())))
    differences, compared = [], []
    for key in sorted(set(a) | set(b)):
        compared.append(f"extension.json:{key}")
        if key not in a or key not in b:
            differences.append({"field": key, "first": a.get(key), "rerun": b.get(key), "rule": "present in both"})
            continue
        leaf = key.rsplit(".", 1)[-1]
        if leaf in ("ari", "ami"):
            if abs(a[key] - b[key]) > TOL:
                differences.append({"field": key, "first": a[key], "rerun": b[key], "rule": "within 1e-9"})
        elif a[key] != b[key]:
            differences.append({"field": key, "first": a[key], "rerun": b[key], "rule": "exact"})

    la = np.load(PKG / "results/extension/labels.npy", allow_pickle=False)
    lb = np.load(rerun_root / "results/extension/labels.npy", allow_pickle=False)
    compared.append("labels.npy (3 x 10740: exact, control, extension)")
    if la.shape != lb.shape or not np.array_equal(la, lb):
        differences.append({"field": "labels.npy", "rule": "exact",
                            "detail": f"shapes {la.shape} {lb.shape}"})

    def events(root):
        rows = [json.loads(x) for x in (root / "results/extension/progress.jsonl").read_text().splitlines() if x]
        return [{k: v for k, v in r.items() if k != "t"} for r in rows]

    compared.append("progress.jsonl events without t")
    if events(PKG) != events(rerun_root):
        differences.append({"field": "progress.jsonl", "rule": "exact without t"})

    run_b = json.loads((rerun_root / "results/extension-run.json").read_text())
    record = {
        "label": "clean rerun",
        "environment": ("same locked environment (environment/.venv from uv.lock, not rebuilt), run from a fresh copy"
                        " of the sealed files with no __pycache__; env -i passing only HOME, PATH, LANG, PRT_TOOLKIT,"
                        " PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1 and an empty XDG_CACHE_HOME; python -B;"
                        " the two input files linked read-only from private/laf-code"),
        "commands": [
            "copy PROTOCOL.md, environment/pyproject.toml, environment/uv.lock, scripts/, src/, tests/ and"
            " results/freeze.json into private/rerun/clean-1/ (seal check printed PASS seal)",
            "cd <toolkit> && python3 -m prt heavy -- /usr/bin/env -i HOME=<home> PATH=/opt/homebrew/bin:/usr/bin:/bin:"
            "/usr/sbin:/sbin LANG=en_US.UTF-8 PRT_TOOLKIT=<toolkit> PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1"
            " XDG_CACHE_HOME=<copy>/.empty-cache <package>/environment/.venv/bin/python -B <copy>/scripts/run_extension.py",
            "environment/.venv/bin/python -B validate/compare_rerun.py <copy> <started> <finished>",
        ],
        "rerun_directory": "private/rerun/clean-1/results/extension/",
        "methods_rerun": ["exact DBSCAN", "LAF-DBSCAN control alpha 1.5", "re-query extension",
                          "budget-matched LAF-DBSCAN control"],
        "started": started,
        "finished": finished,
        "rerun_exit_code": run_b.get("exit_code"),
        "rerun_worker_seconds": run_b.get("seconds"),
        "compared": compared,
        "excluded_fields": ["progress.jsonl t (timestamps)", "extension-run.json seconds",
                            "receipt.json.gz (timing and absolute paths)"],
        "tolerances": {"ari and ami fields": TOL, "every other field and labels.npy": "exact"},
        "matched": not differences,
        "differences": differences,
    }
    with open(PKG / "results/rerun.json", "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": record["matched"], "fields": len(compared), "differences": len(differences)}))


if __name__ == "__main__":
    main()
