"""Write public/data.json from validated results only. Fails if a validation did not pass or a public input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
EXT = "results/extension/extension.json"


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def fmt4(x):
    return "0" if x == 0 else f"{x:.4f}"


def runs_from(ext):
    """The three runs measured on the evaluation pool; every display string is checked against claims.json below."""
    sec, cost, prim = ext["secondary"], ext["costs"], ext["primary"]
    bm = sec["budget_matched_control"]
    skipped = cost["skipped_queries_control"]
    rows = [
        {"id": "control", "name": "Control", "what": "LAF-DBSCAN at alpha 1.5 with the paper's repair step",
         "alpha": "1.5", "recovered": 0, "recovery_share": 0.0, "pool_ari": sec["pool_control"]["ari"], "pool_ami": sec["pool_control"]["ami"],
         "skipped_queries": skipped, "extra_queries": 0, "claim_ids": ["C8", "C4", "C16"],
         "evidence": [f"{EXT}#/secondary/pool_control", f"{EXT}#/costs/skipped_queries_control"]},
        {"id": "extension", "name": "Extension", "what": "the control, then the range query of every point the repair flags, repeated through chains",
         "alpha": "1.5", "recovered": prim["recovered"], "recovery_share": prim["recovery_share"], "pool_ari": sec["pool_extension"]["ari"], "pool_ami": sec["pool_extension"]["ami"],
         "skipped_queries": skipped - cost["extra_queries"], "extra_queries": cost["extra_queries"], "claim_ids": ["C1", "C3", "C4", "C5", "C8"],
         "evidence": [f"{EXT}#/primary", f"{EXT}#/costs/extra_queries", f"{EXT}#/secondary/pool_extension"]},
        {"id": "budget", "name": "Budget-matched control", "what": "LAF-DBSCAN with alpha lowered until it runs the same extra queries",
         "alpha": f"{bm['alpha']}", "recovered": bm["lost_points_recovered"], "recovery_share": bm["recovery_share"], "pool_ari": bm["pool_scores"]["ari"], "pool_ami": bm["pool_scores"]["ami"],
         "skipped_queries": bm["skipped_queries"], "extra_queries": skipped - bm["skipped_queries"], "claim_ids": ["C10", "C4"],
         "evidence": [f"{EXT}#/secondary/budget_matched_control"]},
    ]
    for r in rows:
        r["display"] = {"recovered": f"{r['recovered']:,}", "recovery_share": fmt4(r["recovery_share"]), "pool_ari": fmt4(r["pool_ari"]),
                        "pool_ami": fmt4(r["pool_ami"]), "skipped_queries": f"{r['skipped_queries']:,}", "extra_queries": f"{r['extra_queries']:,}"}
    return rows


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            full = os.path.join(PKG, rel)
            if rel.startswith("private/") and not os.path.exists(full):
                print("skipped hash check, private input not present here:", rel)
                continue
            assert sha256(full) == digest, f"{rel} changed after {name}"
    assert json.load(open(os.path.join(PKG, "results", "rerun.json")))["matched"] is True, "clean rerun did not match"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    ext = json.load(open(os.path.join(PKG, EXT)))
    prim = ext["primary"]
    data = {"schema": 1, "package_version": "1.0.0", "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
            "pool": {"points": prim["pool_points"], "lost_points": prim["lost_points"], "useful_share": 0.20, "no_effect_share": 0.05},
            "runs": runs_from(ext),
            "source_sha256": {EXT: sha256(os.path.join(PKG, EXT))}}
    shown = {v for c in claims for v in c["display_values"]}
    for r in data["runs"]:
        for key, text in r["display"].items():
            assert text in shown, f"{r['id']} {key} shows {text}, which is not a claims.json display value"
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
