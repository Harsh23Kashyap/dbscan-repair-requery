import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import common  # noqa: E402
import run_extension  # noqa: E402


def test_extension_refuses_without_seal(tmp_path):
    with pytest.raises(SystemExit, match="no seal"):
        run_extension.require_seal(tmp_path)


def test_extension_refuses_when_a_sealed_file_changed(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("v1\n")
    common.integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    run_extension.require_seal(tmp_path)
    (tmp_path / "PROTOCOL.md").write_text("v2\n")
    with pytest.raises(SystemExit, match="seal broken"):
        run_extension.require_seal(tmp_path)


def test_refuse_existing_blocks_overwrite(tmp_path):
    out = tmp_path / "extension.json"
    out.write_text(json.dumps({"first": True}))
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        common.refuse_existing(out)
    with pytest.raises(FileExistsError):
        common.integrity.open_new(str(out))
    assert json.loads(out.read_text()) == {"first": True}


def test_decision_categories_follow_protocol_thresholds():
    c = run_extension.category
    assert c(0.25, 50, 1000, 0) == "useful"
    assert c(0.25, 200, 1000, 0) == "partial"
    assert c(0.10, 50, 1000, 0) == "partial"
    assert c(0.01, 50, 1000, 0) == "no useful effect"
    assert c(0.30, 600, 1000, 0) == "failure"
    assert c(0.30, 50, 1000, 1) == "failure"


def test_baseline_runner_refuses_to_overwrite_its_results():
    proc = subprocess.run([sys.executable, str(PKG / "scripts/run_baseline.py")], capture_output=True, text=True)
    if (PKG / "results/baseline/baseline.json").exists():
        assert proc.returncode != 0 and "refusing to overwrite" in (proc.stderr + proc.stdout)


def test_evaluate_runs_end_to_end_on_synthetic_data(monkeypatch):
    sys.path.insert(0, str(PKG / "tests"))
    from test_lafrepro import unit_blobs
    import lafrepro as lr
    X = unit_blobs(seed=5, n=500)
    neighbors, _ = lr.radius_neighbors(X, lr.euclidean_eps(0.12))
    counts = np.array([len(nb) for nb in neighbors], dtype=np.float32)
    pred = (counts * np.random.default_rng(5).uniform(0.2, 1.0, len(X))).astype(np.float32)
    logged = []
    monkeypatch.setattr(run_extension, "log", lambda event, **f: logged.append(event))
    record, labels = run_extension.evaluate(neighbors, pred)
    p = record["primary"]
    assert labels.shape == (3, len(X))
    assert 0 <= p["recovered"] <= p["lost_points"] <= p["pool_points"]
    assert record["secondary"]["exact_noise_points_joined"] == 0
    assert p["category"] in ("useful", "partial", "no useful effect", "failure")
    assert record["costs"]["skipped_queries_control"] > 0 and p["lost_points"] > 0
    assert record["secondary"]["budget_matched_control"]["alpha"] <= 1.5
    json.dumps(record)
