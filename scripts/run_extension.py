"""Sealed extension run: LAF-DBSCAN (control) against LAF-DBSCAN plus re-query of flagged points, on the
released MS-50k test split, endpoint measured on the evaluation pool as PROTOCOL.md fixes it.

Refuses to start unless results/freeze.json exists and every sealed file is unchanged, and refuses to
overwrite any earlier output. Writes results/extension/ and results/extension-run.json.

Usage: python scripts/run_extension.py            (checks the seal, wraps the worker in a gzip receipt)
       python scripts/run_extension.py --worker   (does the computation; also checks the seal)
"""
import json
import sys
import time

import numpy as np

import common
import lafrepro as lr

OUT = common.PKG / "results/extension"
RUN_RECORD = common.PKG / "results/extension-run.json"
SEAL = common.PKG / "results/freeze.json"
USEFUL_SHARE = 0.20
NULL_SHARE = 0.05
QUERY_BUDGET = 0.10
QUERY_FAILURE = 0.50
DISCORDANT_FLOOR = 10
BUDGET_ALPHA_LOW = 1.0


def require_seal(pkg=common.PKG):
    if not (pkg / "results/freeze.json").exists():
        raise SystemExit("no seal at results/freeze.json: run `python3 -m prt seal` first")
    changed = common.integrity.check_seal(str(pkg))
    if changed:
        raise SystemExit("seal broken: " + "; ".join(changed))


def log(event, **fields):
    common.integrity.append_progress(OUT / "progress.jsonl", {"t": round(time.time(), 1), "event": event, **fields})


def category(share, extra, skipped, exact_noise_joined):
    if exact_noise_joined > 0 or extra > QUERY_FAILURE * skipped:
        return "failure"
    if share >= USEFUL_SHARE and extra <= QUERY_BUDGET * skipped:
        return "useful"
    if share < NULL_SHARE:
        return "no useful effect"
    return "partial"


def evaluate(neighbors, pred):
    exact, true_core = lr.exact_dbscan(neighbors, common.MIN_PTS)
    control, cinfo, state = lr.laf_dbscan(neighbors, true_core, pred, common.MIN_PTS, common.ALPHA)
    log("control_done", **cinfo)
    ext, einfo = lr.requery_extension(neighbors, state, common.MIN_PTS)
    labeled_by = einfo.pop("labeled_by")
    log("extension_done", **einfo)

    table = lr.units(exact)
    _, pool = lr.split(table)
    pts = lr.points_of(table, pool)
    lost = pts[(exact[pts] >= 0) & (control[pts] < 0)]
    recovered = lost[ext[lost] >= 0]
    exact_noise_joined = int(((exact[pts] < 0) & (control[pts] < 0) & (ext[pts] >= 0)).sum())
    share = len(recovered) / len(lost) if len(lost) else 0.0
    skipped = cinfo["skipped_queries"]
    verdict = category(share, einfo["extra_queries"], skipped, exact_noise_joined)

    initial = state["flagged"]
    by_initial = int(sum(initial[labeled_by[i]] for i in recovered))

    unit_of = table["unit_of"]
    loo = []
    for u in sorted(set(unit_of[lost].tolist())):
        keep = unit_of[lost] != u
        n = int(keep.sum())
        s = float((ext[lost[keep]] >= 0).mean()) if n else 0.0
        loo.append({"unit_key": int(table["keys"][u]), "share_without_unit": s,
                    "category": category(s, einfo["extra_queries"], skipped, exact_noise_joined)})
    fragile = any(row["category"] != verdict for row in loo)

    def share_stat(points):
        lp = points[(exact[points] >= 0) & (control[points] < 0)]
        return float((ext[lp] >= 0).mean()) if len(lp) else 0.0

    _, se = lr.jackknife_se(table, pool, share_stat)

    target = skipped - einfo["extra_queries"]
    grid = np.round(np.arange(BUDGET_ALPHA_LOW, common.ALPHA + 1e-9, 0.001), 3)
    skips = np.array([(pred < a * common.MIN_PTS).sum() for a in grid])
    matched_alpha = float(grid[int(np.argmin(np.abs(skips - target)))])
    matched, minfo, _ = lr.laf_dbscan(neighbors, true_core, pred, common.MIN_PTS, matched_alpha)
    budget_matched = {"alpha": matched_alpha, "skipped_queries": minfo["skipped_queries"],
                      "target_skipped_queries": int(target),
                      "lost_points_recovered": int((matched[lost] >= 0).sum()),
                      "recovery_share": float((matched[lost] >= 0).mean()) if len(lost) else 0.0,
                      "pool_scores": lr.partition_scores(exact, matched, pts)}
    log("budget_matched_done", alpha=matched_alpha, skipped_queries=minfo["skipped_queries"])
    record = {
        "primary": {"pool_points": int(len(pts)), "lost_points": int(len(lost)), "recovered": int(len(recovered)),
                    "recovery_share": share, "category": verdict, "fragile": fragile},
        "mechanism_check": {"recovered_by_initially_flagged": by_initial,
                            "recovered_by_chain": int(len(recovered)) - by_initial},
        "costs": {"skipped_queries_control": skipped, "extra_queries": einfo["extra_queries"],
                  "extra_over_skipped": einfo["extra_queries"] / skipped if skipped else None, "initially_flagged": einfo["initially_flagged"],
                  "flagged_in_chain": einfo["flagged_in_chain"]},
        "secondary": {
            "pool_control": lr.partition_scores(exact, control, pts),
            "pool_extension": lr.partition_scores(exact, ext, pts),
            "full_split_control": lr.partition_scores(exact, control),
            "full_split_extension": lr.partition_scores(exact, ext),
            "discordant_points": int(len(recovered)) + exact_noise_joined,
            "discordant_floor_met": int(len(recovered)) + exact_noise_joined >= DISCORDANT_FLOOR,
            "sign_test_one_sided_p": 0.5 ** len(recovered) if exact_noise_joined == 0 and len(recovered) else None,
            "exact_noise_points_joined": exact_noise_joined,
            "recovery_share_jackknife_se": se,
            "leave_one_unit_out": loo,
            "budget_matched_control": budget_matched,
        },
    }
    return record, np.stack([exact, control, ext])


def worker():
    require_seal()
    X, pred = common.load_inputs()
    neighbors, rechecked = lr.radius_neighbors(X, lr.euclidean_eps(common.EPS_COS))
    record, labels = evaluate(neighbors, pred)
    record["boundary_pairs_rechecked"] = rechecked
    with common.integrity.open_new(OUT / "extension.json", "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    with common.integrity.open_new(OUT / "labels.npy", "xb") as f:
        np.save(f, labels, allow_pickle=False)
    log("written", files=["results/extension/extension.json", "results/extension/labels.npy"])
    print(json.dumps(record["primary"], indent=1))


def main():
    if "--worker" in sys.argv:
        worker()
        return
    require_seal()
    for path in (OUT / "extension.json", OUT / "labels.npy", OUT / "receipt.json.gz", RUN_RECORD):
        common.refuse_existing(path)
    OUT.mkdir(parents=True, exist_ok=True)
    receipt = common.integrity.run_with_receipt(
        [sys.executable, __file__, "--worker"], str(OUT / "receipt.json.gz"), cwd=str(common.PKG), timeout=1800,
        inputs=[str(common.DATA), str(common.PRED)])
    outputs = [p for p in ("results/extension/extension.json", "results/extension/labels.npy",
                           "results/extension/receipt.json.gz", "results/extension/progress.jsonl")
               if (common.PKG / p).exists()]
    with common.integrity.open_new(RUN_RECORD, "x") as f:
        json.dump({"ran": receipt["returncode"] == 0, "exit_code": receipt["returncode"],
                   "failure_kept": receipt["returncode"] != 0, "seconds": receipt["seconds"],
                   "outputs": outputs}, f, indent=1)
        f.write("\n")
    print(receipt["stdout"][-3000:])
    print(receipt["stderr"][-3000:], file=sys.stderr)
    sys.exit(0 if receipt["returncode"] == 0 else 1)


if __name__ == "__main__":
    main()
