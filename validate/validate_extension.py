"""Separate validator for results/extension/.

Recomputes the primary endpoint and the reported counts from the raw outputs
(extension.json, labels.npy, progress.jsonl), the two released input files and
PROTOCOL.md. It does not import src/ or scripts/. Exact DBSCAN, the cohort
split, the noise status of the control and the extension, the flag chain and
the budget-matched alpha are rebuilt here from the protocol text.

Usage: environment/.venv/bin/python validate/validate_extension.py
       [--ext-dir results/extension] [--out results/extension-validation.json]
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score

PKG = Path(__file__).resolve().parent.parent
DATA = "private/laf-code/ds/MS_50k.test.npy"
PRED = "private/laf-code/prediction/MS_50k_eps_0.55_tau_5.output"
DATA_HASH = ("f8d31ed9", "6edf0c")
PRED_HASH = ("f6930783", "aaae8")
EPS_COS = 0.55
TAU = 5
ALPHA = 1.5
SALT = "laf-ms50k-split-v1:"
METRIC_TOL = 1e-9
SHARE_TOL = 1e-12


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def neighbor_graph(x):
    """Cosine distance <= eps, self included; also counts pairs within 1e-6 of eps."""
    x = x.astype(np.float64)
    n = len(x)
    rows, cols, near, finite = [], [], 0, True
    for start in range(0, n, 1000):
        with np.errstate(all="ignore"):
            sim = x[start:start + 1000] @ x.T
        finite &= bool(np.isfinite(sim).all())
        r, c = np.nonzero(sim >= 1.0 - EPS_COS)
        rows.append(r + start)
        cols.append(c)
        near += int(np.count_nonzero(np.abs(sim - (1.0 - EPS_COS)) < 1e-6))
    r = np.concatenate(rows)
    c = np.concatenate(cols)
    adj = csr_matrix((np.ones(len(r), dtype=np.int32), (r, c)), shape=(n, n))
    return adj, near // 2, finite


def unit_hash(key):
    return int(hashlib.sha256((SALT + str(int(key))).encode()).hexdigest()[:16], 16)


def category(share, extra_over_skipped, noise_joined):
    if noise_joined > 0 or extra_over_skipped > 0.50:
        return "failure"
    if share >= 0.20 and extra_over_skipped <= 0.10:
        return "useful"
    if share < 0.05:
        return "no useful effect"
    return "partial"


def build_context(pkg, ext_dir):
    x = np.load(pkg / DATA, allow_pickle=False)
    raw_pred = np.load(pkg / PRED, allow_pickle=False)
    # PROTOCOL.md "column 1" is 1-based: index 1 of this (10740, 2) npy is all zero (checked).
    pred = raw_pred[:, 0].astype(np.float64)
    adj, near, finite = neighbor_graph(x)
    deg = np.asarray(adj.sum(axis=1)).ravel()
    core = deg >= TAU
    core_idx = np.flatnonzero(core)
    sub = adj[core_idx][:, core_idx]
    _, comp = connected_components(sub, directed=False)
    core_comp = np.full(len(x), -1)
    core_comp[core_idx] = comp
    clustered_exact = core | (np.asarray(adj[:, core_idx].sum(axis=1)).ravel() > 0)

    def laf(alpha):
        queried = (pred >= alpha * TAU) & core
        reached = np.asarray(adj[:, np.flatnonzero(queried)].sum(axis=1)).ravel() > 0
        return queried, queried | reached, int(np.count_nonzero(pred < alpha * TAU))

    queried, ctrl_clustered, skipped = laf(ALPHA)
    partial = np.asarray(adj[:, np.flatnonzero(queried)].sum(axis=1)).ravel()
    flagged0 = (~queried) & (partial >= TAU)
    q = queried | flagged0
    while True:
        partial = np.asarray(adj[:, np.flatnonzero(q)].sum(axis=1)).ravel()
        new = (~q) & (partial >= TAU)
        if not new.any():
            break
        q |= new
    flagged_all = q & ~queried
    ext_clustered = q | (np.asarray(adj[:, np.flatnonzero(q)].sum(axis=1)).ravel() > 0)
    near_flag0 = np.asarray(adj[:, np.flatnonzero(flagged0)].sum(axis=1)).ravel() > 0

    grid = [round(1.0 + 0.001 * i, 3) for i in range(501)]
    grid_skipped = {a: int(np.count_nonzero(pred < a * TAU)) for a in grid}

    progress = [json.loads(line) for line in (ext_dir / "progress.jsonl").read_text().splitlines() if line.strip()]
    return {
        "pred": pred, "pred_col2_zero": bool(np.all(raw_pred[:, 1] == 0)), "sim_finite": finite,
        "unit_norm_dev": float(np.abs(np.linalg.norm(x.astype(np.float64), axis=1) - 1).max()), "adj": adj, "near_boundary_pairs": near, "core": core, "core_comp": core_comp,
        "clustered_exact": clustered_exact, "ctrl_clustered": ctrl_clustered, "ext_clustered": ext_clustered,
        "confirmed_core": int(queried.sum()), "skipped": skipped, "flagged0": int(flagged0.sum()),
        "flagged_chain": int(flagged_all.sum() - flagged0.sum()), "near_flag0": near_flag0,
        "grid_skipped": grid_skipped, "laf": laf, "progress": progress,
        "data_sha": sha256(pkg / DATA), "pred_sha": sha256(pkg / PRED),
    }


def cohort(exact):
    units = {}
    for i in np.flatnonzero(exact == -1):
        units[int(i)] = np.array([i])
    for lab in np.unique(exact[exact >= 0]):
        idx = np.flatnonzero(exact == lab)
        units[int(idx.min())] = idx
    hashes = {k: unit_hash(k) for k in units}
    pool_keys = [k for k in units if hashes[k] % 5 != 0]
    dev_keys = [k for k in units if hashes[k] % 5 == 0]
    return units, hashes, pool_keys, dev_keys


def run_checks(ext, labels, ctx):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})

    exact, ctrl, extn = labels[0], labels[1], labels[2]
    n = len(ctx["pred"])
    check("labels shape is 3 x 10740 int", labels.shape == (3, n) and labels.dtype.kind == "i", labels.shape)
    check("input hash: test split matches PROTOCOL.md prefix and suffix",
          ctx["data_sha"].startswith(DATA_HASH[0]) and ctx["data_sha"].endswith(DATA_HASH[1]), ctx["data_sha"])
    check("input hash: predictions match PROTOCOL.md prefix and suffix",
          ctx["pred_sha"].startswith(PRED_HASH[0]) and ctx["pred_sha"].endswith(PRED_HASH[1]), ctx["pred_sha"])
    check("prediction file: second column all zero, first column used", ctx["pred_col2_zero"])
    check("similarity matrix finite and rows unit length within 1e-6",
          ctx["sim_finite"] and ctx["unit_norm_dev"] < 1e-6, f"max norm deviation {ctx['unit_norm_dev']:.2e}")
    check("no neighbor pair within 1e-6 of eps (no boundary ambiguity)", ctx["near_boundary_pairs"] == 0,
          f"{ctx['near_boundary_pairs']} pairs")

    core, core_comp = ctx["core"], ctx["core_comp"]
    check("exact row: noise set equals recomputed DBSCAN noise",
          np.array_equal(exact == -1, ~ctx["clustered_exact"]),
          f"{int((exact == -1).sum())} stored, {int((~ctx['clustered_exact']).sum())} recomputed")
    pairs = set(zip(exact[core].tolist(), core_comp[core].tolist()))
    one_to_one = len(pairs) == len({a for a, _ in pairs}) == len({b for _, b in pairs})
    check("exact row: core partition equals recomputed core components (one to one)", one_to_one,
          f"{len(pairs)} label pairs, {len(set(core_comp[core].tolist()))} components")
    comp_to_label = {b: a for a, b in pairs}
    adj = ctx["adj"]
    bad_border = 0
    for i in np.flatnonzero((~core) & (exact >= 0)):
        nb = adj.indices[adj.indptr[i]:adj.indptr[i + 1]]
        allowed = {comp_to_label.get(c) for c in core_comp[nb[core[nb]]].tolist()}
        if int(exact[i]) not in allowed:
            bad_border += 1
    check("exact row: every border point carries the label of a core neighbor", bad_border == 0,
          f"{bad_border} violations")
    n_clusters = len(np.unique(exact[exact >= 0]))
    check("exact row: 183 clusters and 7,035 of 10,740 noise (Table 2: 183, 0.65)",
          n_clusters == 183 and int((exact == -1).sum()) == 7035, f"{n_clusters} clusters")

    units, hashes, pool_keys, dev_keys = cohort(exact)
    pool = np.zeros(n, dtype=bool)
    for k in pool_keys:
        pool[units[k]] = True
    pool_clusters = sum(1 for k in pool_keys if len(units[k]) > 1 or exact[units[k][0]] >= 0)
    dev_points = sum(len(units[k]) for k in dev_keys)
    check("split: 7,218 units, development 1,434 units and 3,463 points",
          len(units) == 7218 and len(dev_keys) == 1434 and dev_points == 3463,
          f"{len(units)} units, {len(dev_keys)} dev units, {dev_points} dev points")
    check("split: pool 5,784 units, 7,277 points, 142 exact clusters",
          len(pool_keys) == 5784 and int(pool.sum()) == 7277 and pool_clusters == 142,
          f"{len(pool_keys)} units, {int(pool.sum())} points, {pool_clusters} clusters")
    p = ext["primary"]
    check("reported pool_points equals recomputed pool size", p["pool_points"] == int(pool.sum()), p["pool_points"])

    check("control row noise status equals rebuilt LAF control (alpha 1.5)",
          np.array_equal(ctrl != -1, ctx["ctrl_clustered"]),
          f"{int((ctrl == -1).sum())} stored noise, {int((~ctx['ctrl_clustered']).sum())} rebuilt")
    check("extension row noise status equals rebuilt flag chain",
          np.array_equal(extn != -1, ctx["ext_clustered"]),
          f"{int((extn == -1).sum())} stored noise, {int((~ctx['ext_clustered']).sum())} rebuilt")
    check("identity: the extension never removes a point from a cluster",
          not np.any((ctrl != -1) & (extn == -1)), int(np.count_nonzero((ctrl != -1) & (extn == -1))))
    split_ctrl = sum(1 for c in np.unique(ctrl[ctrl >= 0]) if len(np.unique(extn[ctrl == c])) != 1)
    check("identity: each control cluster lies inside one extension cluster (union only)", split_ctrl == 0,
          f"{split_ctrl} control clusters split")

    lost = pool & (exact != -1) & (ctrl == -1)
    rec = lost & (extn != -1)
    n_lost, n_rec = int(lost.sum()), int(rec.sum())
    share = n_rec / n_lost if n_lost else float("nan")
    noise_joined = int(np.count_nonzero(pool & (exact == -1) & (extn != -1)))
    c = ext["costs"]
    extra = ctx["flagged0"] + ctx["flagged_chain"]
    eos = extra / ctx["skipped"]
    cat = category(share, eos, noise_joined)
    check("primary: lost points", p["lost_points"] == n_lost, f"reported {p['lost_points']}, recomputed {n_lost}")
    check("primary: recovered points", p["recovered"] == n_rec, f"reported {p['recovered']}, recomputed {n_rec}")
    check("primary: recovery share", abs(p["recovery_share"] - share) <= SHARE_TOL,
          f"reported {p['recovery_share']}, recomputed {share}")
    check("primary: category from the PROTOCOL.md thresholds", p["category"] == cat, f"recomputed {cat}")
    check("secondary: exact noise points joined", ext["secondary"]["exact_noise_points_joined"] == noise_joined,
          noise_joined)

    check("costs: skipped queries (predicted count under 7.5)", c["skipped_queries_control"] == ctx["skipped"],
          f"reported {c['skipped_queries_control']}, recomputed {ctx['skipped']}")
    check("costs: initially flagged", c["initially_flagged"] == ctx["flagged0"], f"recomputed {ctx['flagged0']}")
    check("costs: flagged in the chain", c["flagged_in_chain"] == ctx["flagged_chain"],
          f"recomputed {ctx['flagged_chain']}")
    check("costs: extra queries equal initially flagged plus chain",
          c["extra_queries"] == extra == c["initially_flagged"] + c["flagged_in_chain"], f"recomputed {extra}")
    check("costs: extra over skipped", abs(c["extra_over_skipped"] - eos) <= SHARE_TOL, f"recomputed {eos}")
    prog = {e["event"]: e for e in ctx["progress"]}
    cd = prog.get("control_done", {})
    check("progress log: confirmed, true and skipped true cores",
          cd.get("confirmed_core") == ctx["confirmed_core"] and cd.get("true_core") == int(core.sum())
          and cd.get("skipped_true_core") == int(core.sum()) - ctx["confirmed_core"]
          and cd.get("skipped_queries") == ctx["skipped"] and cd.get("flagged_false_negatives") == ctx["flagged0"],
          f"confirmed {ctx['confirmed_core']}, true {int(core.sum())}")

    m = ext["mechanism_check"]
    by_init = int(np.count_nonzero(rec & ctx["near_flag0"]))
    check("mechanism: recovered by initially flagged and by chain",
          m["recovered_by_initially_flagged"] == by_init and m["recovered_by_chain"] == n_rec - by_init,
          f"recomputed {by_init} and {n_rec - by_init}")

    s = ext["secondary"]
    for tag, lab, mask in (("pool_control", ctrl, pool), ("pool_extension", extn, pool),
                           ("full_split_control", ctrl, slice(None)), ("full_split_extension", extn, slice(None))):
        ari = adjusted_rand_score(exact[mask], lab[mask])
        ami = adjusted_mutual_info_score(exact[mask], lab[mask])
        check(f"metric: {tag} ARI and AMI within 1e-9",
              abs(s[tag]["ari"] - ari) <= METRIC_TOL and abs(s[tag]["ami"] - ami) <= METRIC_TOL,
              f"ARI {ari}, AMI {ami}")

    agree_c = (exact == -1) == (ctrl == -1)
    agree_e = (exact == -1) == (extn == -1)
    disc = pool & (agree_c != agree_e)
    n_disc = int(disc.sum())
    k_ext = int(np.count_nonzero(disc & agree_e))
    p_sign = sum(math.comb(n_disc, i) for i in range(k_ext, n_disc + 1)) / 2 ** n_disc if n_disc else 1.0
    check("secondary: discordant points and floor of 10",
          s["discordant_points"] == n_disc and s["discordant_floor_met"] == (n_disc >= 10), n_disc)
    check("secondary: descriptive one-sided sign test value", abs(s["sign_test_one_sided_p"] - p_sign) <= SHARE_TOL,
          f"{p_sign} (not reportable under the floor)")

    lost_by_unit = {k: int(lost[units[k]].sum()) for k in pool_keys}
    rec_by_unit = {k: int(rec[units[k]].sum()) for k in pool_keys}
    groups = {}
    for k in pool_keys:
        g = (hashes[k] // 5) % 20
        groups.setdefault(g, [0, 0])
        groups[g][0] += lost_by_unit[k]
        groups[g][1] += rec_by_unit[k]
    thetas = [(n_rec - groups[g][1]) / (n_lost - groups[g][0]) for g in sorted(groups)]
    G = len(thetas)
    tbar = sum(thetas) / G
    se = math.sqrt((G - 1) / G * sum((t - tbar) ** 2 for t in thetas))
    check("secondary: delete-a-group jackknife SE (20 groups)",
          G == 20 and abs(s["recovery_share_jackknife_se"] - se) <= METRIC_TOL, f"{G} groups, SE {se}")

    loo_expected = {}
    for k in pool_keys:
        if lost_by_unit[k] > 0:
            sh = (n_rec - rec_by_unit[k]) / (n_lost - lost_by_unit[k])
            loo_expected[k] = (sh, category(sh, eos, noise_joined))
    loo = {e["unit_key"]: e for e in s["leave_one_unit_out"]}
    loo_ok = set(loo) == set(loo_expected) and all(
        abs(loo[k]["share_without_unit"] - v[0]) <= SHARE_TOL and loo[k]["category"] == v[1]
        for k, v in loo_expected.items())
    check("secondary: leave-one-unit-out shares and categories", loo_ok,
          f"{len(loo_expected)} units hold lost points, {len(loo)} reported")
    fragile = any(v[1] != cat for v in loo_expected.values())
    check("primary: fragile flag", p["fragile"] == fragile, fragile)

    bm = s["budget_matched_control"]
    target = ctx["skipped"] - extra
    best = min(abs(v - target) for v in ctx["grid_skipped"].values())
    best_alphas = [a for a, v in ctx["grid_skipped"].items() if abs(v - target) == best]
    check("budget-matched: alpha minimizes the skipped-query gap on the 1.000 to 1.500 grid",
          bm["target_skipped_queries"] == target and bm["alpha"] in best_alphas
          and bm["skipped_queries"] == ctx["grid_skipped"].get(bm["alpha"]),
          f"target {target}, minimizers {best_alphas}")
    _, bm_clustered, _ = ctx["laf"](bm["alpha"])
    bm_rec = int(np.count_nonzero(lost & bm_clustered))
    check("budget-matched: recovered lost points from rebuilt noise status",
          bm["lost_points_recovered"] == bm_rec and abs(bm["recovery_share"] - bm_rec / n_lost) <= SHARE_TOL,
          f"recomputed {bm_rec} of {n_lost}")

    recomputed = {
        "primary_endpoint": share, "lost_points": n_lost, "recovered": n_rec, "category": cat,
        "pool_points": int(pool.sum()), "extra_queries": extra, "skipped_queries_control": ctx["skipped"],
        "exact_noise_points_joined": noise_joined, "discordant_points": n_disc, "jackknife_se": se,
        "budget_matched_alpha_minimizers": best_alphas, "budget_matched_recovered": bm_rec,
    }
    return checks, recomputed


def corruptions(ext, labels):
    rng = np.random.default_rng(20261202)
    exact, ctrl, extn = labels
    out = []

    lab = labels.copy()
    lab[2] = lab[2][rng.permutation(lab.shape[1])]
    out.append(("reorder: extension labels permuted", ext, lab))

    e = copy.deepcopy(ext)
    e["primary"]["recovery_share"] += 0.001
    out.append(("score change: recovery share raised by 0.001", e, labels))

    e = copy.deepcopy(ext)
    e["secondary"]["pool_extension"]["ari"] += 1e-6
    out.append(("score change: pool extension ARI raised by 1e-6", e, labels))

    lab = labels.copy()
    clusters = np.unique(exact[exact >= 0])
    a = np.flatnonzero(exact == clusters[0])[0]
    lab[0][a] = clusters[1]
    out.append(("membership change: one point moved between exact clusters", ext, lab))

    e = copy.deepcopy(ext)
    e["secondary"]["leave_one_unit_out"][0]["unit_key"] = -7
    out.append(("membership change: unit key replaced in the leave-one-unit-out list", e, labels))

    lab = labels.copy()
    flip = np.flatnonzero((ctrl == -1) & (extn != -1) & (exact != -1))[0]
    lab[2][flip] = -1
    out.append(("label flip: one recovered point set to noise in the extension", ext, lab))

    lab = labels.copy()
    flip = np.flatnonzero((exact != -1) & (ctrl == -1) & (extn == -1))[0]
    lab[1][flip] = lab[0][flip]
    out.append(("label flip: one lost point marked clustered in the control", ext, lab))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext-dir", default="results/extension")
    ap.add_argument("--out", default="results/extension-validation.json")
    args = ap.parse_args()
    ext_dir = PKG / args.ext_dir
    ext = json.loads((ext_dir / "extension.json").read_text())
    labels = np.load(ext_dir / "labels.npy", allow_pickle=False)
    ctx = build_context(PKG, ext_dir)

    checks, recomputed = run_checks(ext, labels, ctx)
    tests = []
    for name, e, lab in corruptions(ext, labels):
        cchecks, _ = run_checks(e, lab, ctx)
        failed = [c["name"] for c in cchecks if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})

    rel = lambda p: str(Path(p).resolve().relative_to(PKG))
    record = {
        "validator": "validate/validate_extension.py",
        "inputs": {
            rel(ext_dir / "extension.json"): sha256(ext_dir / "extension.json"),
            rel(ext_dir / "labels.npy"): sha256(ext_dir / "labels.npy"),
            rel(ext_dir / "progress.jsonl"): sha256(ext_dir / "progress.jsonl"),
            DATA: ctx["data_sha"],
            PRED: ctx["pred_sha"],
            "PROTOCOL.md": sha256(PKG / "PROTOCOL.md"),
        },
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": recomputed,
        "not_recomputed": [
            "budget-matched pool ARI and AMI: its labels are not in the raw outputs",
            "cluster identities inside the control and extension rows beyond noise status and the union identity:"
            " the LAF merge order was not rebuilt",
        ],
        "label": "separately implemented local validation",
    }
    with open(PKG / args.out, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "failed": [c["name"] for c in checks if not c["ok"]],
                      "not_rejected": [t["name"] for t in tests if not t["rejected"]],
                      "primary_endpoint": share_str(recomputed)}, indent=1))


def share_str(r):
    return f"{r['recovered']} of {r['lost_points']} = {r['primary_endpoint']:.6f}"


if __name__ == "__main__":
    main()
