"""Second discriminating-power check, development slice and control run only, for the redesigned
primary endpoint (share of lost points the extension recovers). Writes results/baseline/power-check.json.

A lost point is one exact DBSCAN puts in a cluster and LAF-DBSCAN (alpha 1.5) labels noise.
"""
import json
import math

import numpy as np

import common
import lafrepro as lr

OUT = common.PKG / "results/baseline/power-check.json"
FRACTIONS = (0.25, 0.5, 0.75, 1.0)
FLOOR = 0.05


def main():
    common.refuse_existing(OUT)
    X, pred = common.load_inputs()
    neighbors, _ = lr.radius_neighbors(X, lr.euclidean_eps(common.EPS_COS))
    exact, true_core = lr.exact_dbscan(neighbors, common.MIN_PTS)
    control, _, state = lr.laf_dbscan(neighbors, true_core, pred, common.MIN_PTS, common.ALPHA)
    table = lr.units(exact)
    dev, pool = lr.split(table)
    near = np.zeros(len(X), dtype=bool)
    for p in np.flatnonzero(state["flagged"]):
        near[neighbors[p]] = True

    lost_all = (exact >= 0) & (control < 0)
    unit_of = table["unit_of"]

    def proxy(points):
        lost = points[lost_all[points]]
        return float(near[lost].mean()) if len(lost) else 0.0

    dev_points = lr.points_of(table, dev)
    lost_dev = dev_points[lost_all[dev_points]]
    p_hat, se = lr.jackknife_se(table, dev, proxy)
    srs_var = p_hat * (1 - p_hat) / len(lost_dev)
    deff = max(1.0, se ** 2 / srs_var) if srs_var > 0 else 1.0
    per_unit = np.bincount(unit_of[lost_dev])
    per_unit = per_unit[per_unit > 0]
    kish_units = float(per_unit.sum() ** 2 / (per_unit ** 2).sum())

    kinds = np.array(table["kinds"])
    dev_clusters = int(((kinds == "cluster") & dev).sum())
    ladder = []
    for f in FRACTIONS:
        mask = lr.cohort_units(table, pool, f)
        cohort_clusters = int(((kinds == "cluster") & mask).sum())
        n_lost = len(lost_dev) * cohort_clusters / dev_clusters
        half = 1.96 * math.sqrt(0.25 * deff / n_lost)
        half_icc1 = 1.96 * 0.5 / math.sqrt(kish_units * cohort_clusters / dev_clusters)
        ladder.append({"fraction": f, "cohort_cluster_units": cohort_clusters, "projected_lost_points": n_lost,
                       "half_width_worst_case_p": half, "half_width_if_whole_clusters_share_fate": half_icc1,
                       "clears_floor": half <= FLOOR})
    record = {
        "dev_lost_points": int(len(lost_dev)),
        "dev_cluster_units": dev_clusters,
        "dev_units_holding_lost_points": int(len(per_unit)),
        "dev_kish_effective_units": kish_units,
        "proxy_share_within_eps_of_flagged": p_hat,
        "proxy_jackknife_se": se,
        "design_effect": deff,
        "precision_floor_half_width": FLOOR,
        "ladder": ladder,
        "chosen": next((row for row in ladder if row["clears_floor"]), None),
    }
    with common.integrity.open_new(OUT, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
