"""Check an exported run comparison against the site's data.json: provenance, claim ids and every shown value.

Usage: python3 website/tools/check_export.py <export.json> [data.json]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.path.join(HERE, "..", "public", "data.json")


def check(export, data):
    problems = []
    for key in ("package_version", "data_sha256"):
        if export.get(key) != data.get(key):
            problems.append(f"{key} does not match data.json")
    if export.get("kind") != "laf-repair-run-comparison":
        problems.append("not a run comparison export")
    runs = {r["id"]: r for r in data["runs"]}
    a, b = runs.get(export.get("run_a")), runs.get(export.get("run_b"))
    if not a or not b:
        return problems + ["unknown run id"]
    expected_ids = set(a["claim_ids"]) | set(b["claim_ids"])
    if set(export.get("claim_ids", [])) != expected_ids:
        problems.append("claim_ids do not match the two runs")
    known = {c["id"] for c in data["claims"]}
    problems += [f"unknown claim {c}" for c in export.get("claim_ids", []) if c not in known]
    rows = export.get("rows", [])
    if not rows:
        problems.append("no rows")
    for row in rows:
        key = row.get("measure")
        if key not in a["display"]:
            problems.append(f"unknown measure {key}")
        elif row.get("a") != a["display"][key] or row.get("b") != b["display"][key]:
            problems.append(f"value for {key} differs from data.json")
    return problems


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    export = json.load(open(sys.argv[1]))
    data = json.load(open(sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DATA))
    problems = check(export, data)
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"({len(export.get('rows', []))} rows)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
