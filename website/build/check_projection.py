"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from project_data import EXT, PKG, runs_from  # noqa: E402

DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    ext = json.load(open(os.path.join(PKG, EXT)))
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")
    if data["runs"] != runs_from(ext):
        problems.append("runs differ from results/extension/extension.json")
    prim = ext["primary"]
    if (data["pool"]["points"], data["pool"]["lost_points"]) != (prim["pool_points"], prim["lost_points"]):
        problems.append("pool counts differ from results/extension/extension.json")
    digest = hashlib.sha256(open(os.path.join(PKG, EXT), "rb").read()).hexdigest()
    if data["source_sha256"].get(EXT) != digest:
        problems.append("source hash differs")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the body")
    for r in data["runs"]:
        for cid in r["claim_ids"]:
            if cid not in claims:
                problems.append(f"run {r['id']} cites unknown claim {cid}")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
