"""Baseline fidelity run: exact DBSCAN (Table 2) and LAF-DBSCAN at alpha 1.5 (Table 5) on the released
MS-50k test split, plus the development-slice discriminating-power check. Writes results/baseline/.

Usage: python scripts/run_baseline.py            (wraps the worker in a gzip receipt)
       python scripts/run_baseline.py --worker   (does the computation)
"""
import json
import math
import sys
import time

import common
import lafrepro as lr

OUT = common.PKG / "results/baseline"
ALPHAS_DEV = (1.0, 1.5, 2.0)
FRACTIONS = (0.25, 0.5, 0.75, 1.0)
PRECISION_FLOOR = 0.02


def log(event, **fields):
    common.integrity.append_progress(OUT / "progress.jsonl", {"t": round(time.time(), 1), "event": event, **fields})


def worker():
    X, pred = common.load_inputs()
    eps = lr.euclidean_eps(common.EPS_COS)
    log("inputs_checked", points=len(X), dim=int(X.shape[1]), eps_euclidean=eps)
    neighbors, rechecked = lr.radius_neighbors(X, eps)
    log("neighbors_done", boundary_pairs_rechecked=rechecked)
    exact, true_core = lr.exact_dbscan(neighbors, common.MIN_PTS)
    clusters = len(set(exact[exact >= 0].tolist()))
    noise_ratio = float((exact < 0).mean())
    log("exact_done", clusters=clusters, noise_ratio=noise_ratio)

    runs = {}
    for a in ALPHAS_DEV:
        labels, info, state = lr.laf_dbscan(neighbors, true_core, pred, common.MIN_PTS, a)
        runs[a] = (labels, info, state)
        log("laf_done", **info)
    laf_labels, laf_info, laf_state = runs[common.ALPHA]
    full = lr.partition_scores(exact, laf_labels)

    table = lr.units(exact)
    dev, pool = lr.split(table)
    dev_points = lr.points_of(table, dev)
    dev_scores = {str(a): lr.partition_scores(exact, runs[a][0], dev_points) for a in ALPHAS_DEV}

    def paired(a, b):
        return lambda pts: (lr.partition_scores(exact, runs[a][0], pts)["ari"]
                            - lr.partition_scores(exact, runs[b][0], pts)["ari"])

    d_low, se_low = lr.jackknife_se(table, dev, paired(1.0, 1.5))
    d_high, se_high = lr.jackknife_se(table, dev, paired(1.5, 2.0))
    _, se_ctrl = lr.jackknife_se(table, dev, lambda pts: lr.partition_scores(exact, laf_labels, pts)["ari"])
    se_proxy = max(se_low, se_high)
    n_dev_units = int(dev.sum())
    ladder = []
    for f in FRACTIONS:
        mask = lr.cohort_units(table, pool, f)
        half = 1.96 * se_proxy * math.sqrt(n_dev_units / int(mask.sum()))
        ladder.append({"fraction": f, "units": int(mask.sum()), "points": int(len(lr.points_of(table, mask))),
                       "projected_half_width": half, "clears_floor": half <= PRECISION_FLOOR})
    chosen = next((row for row in ladder if row["clears_floor"]), None)

    stop, flagged = laf_state["stop"], laf_state["flagged"]
    near_flagged = set()
    for p in flagged.nonzero()[0]:
        near_flagged.update(int(q) for q in neighbors[p])
    lost = [int(i) for i in dev_points if exact[i] >= 0 and laf_labels[i] < 0]
    mechanism = {"dev_points_exact_member_control_noise": len(lost),
                 "of_which_within_eps_of_flagged": sum(i in near_flagged for i in lost)}

    ordering = (dev_scores["1.0"]["ari"] >= dev_scores["1.5"]["ari"] >= dev_scores["2.0"]["ari"]
                and runs[1.0][1]["skipped_queries"] < runs[1.5][1]["skipped_queries"] < runs[2.0][1]["skipped_queries"])
    record = {
        "fidelity": {
            "exact_dbscan": {"clusters": clusters, "noise_ratio": noise_ratio, "true_core": int(true_core.sum()),
                             "boundary_pairs_rechecked": rechecked},
            "laf_dbscan_alpha_1.5_full_split": {**full, **laf_info},
        },
        "split": {"units": len(table["keys"]), "dev_units": n_dev_units, "pool_units": int(pool.sum()),
                  "dev_points": int(len(dev_points)), "pool_points": int(len(lr.points_of(table, pool)))},
        "dev_slice": {
            "scores_by_alpha": dev_scores,
            "skipped_queries_by_alpha": {str(a): runs[a][1]["skipped_queries"] for a in ALPHAS_DEV},
            "flagged_by_alpha": {str(a): runs[a][1]["flagged_false_negatives"] for a in ALPHAS_DEV},
            "ordering_holds": bool(ordering),
            "paired_ari_alpha1.0_minus_1.5": {"diff": d_low, "jackknife_se": se_low},
            "paired_ari_alpha1.5_minus_2.0": {"diff": d_high, "jackknife_se": se_high},
            "control_ari_jackknife_se": se_ctrl,
            "mechanism_precheck": mechanism,
        },
        "cohort_projection": {"precision_floor_half_width": PRECISION_FLOOR, "se_proxy": se_proxy,
                              "ladder": ladder, "chosen": chosen},
    }
    with common.integrity.open_new(OUT / "baseline.json", "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    log("written", file="results/baseline/baseline.json")
    print(json.dumps(record["fidelity"], indent=1))


def main():
    if "--worker" in sys.argv:
        worker()
        return
    common.refuse_existing(OUT / "baseline.json")
    common.refuse_existing(OUT / "receipt.json.gz")
    OUT.mkdir(parents=True, exist_ok=True)
    receipt = common.integrity.run_with_receipt(
        [sys.executable, __file__, "--worker"], str(OUT / "receipt.json.gz"), cwd=str(common.PKG), timeout=1800,
        inputs=[str(common.DATA), str(common.PRED)])
    print(receipt["stdout"][-3000:])
    print(receipt["stderr"][-3000:], file=sys.stderr)
    sys.exit(0 if receipt["returncode"] == 0 else 1)


if __name__ == "__main__":
    main()
