import sys
from pathlib import Path

import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lafrepro as lr  # noqa: E402


def unit_blobs(seed=0, n=300, d=16):
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(6, d))
    X = centers[rng.integers(0, 6, n)] + 0.35 * rng.normal(size=(n, d))
    return (X / np.linalg.norm(X, axis=1, keepdims=True)).astype(np.float32)


def test_radius_neighbors_match_direct_distances():
    X = unit_blobs()
    eps = lr.euclidean_eps(0.2)
    got, _ = lr.radius_neighbors(X, eps, block=64)
    X64 = X.astype(np.float64)
    for i in range(0, len(X), 17):
        direct = np.flatnonzero(np.sqrt(((X64 - X64[i]) ** 2).sum(axis=1)) <= eps)
        assert np.array_equal(np.sort(got[i]), direct)


def test_exact_dbscan_matches_sklearn_on_cores_and_noise():
    X = unit_blobs(seed=1)
    eps = lr.euclidean_eps(0.2)
    neighbors, _ = lr.radius_neighbors(X, eps)
    ours, is_core = lr.exact_dbscan(neighbors, 5)
    ref = DBSCAN(eps=eps, min_samples=5).fit(X.astype(np.float64))
    ref_core = np.zeros(len(X), dtype=bool)
    ref_core[ref.core_sample_indices_] = True
    assert np.array_equal(is_core, ref_core)
    assert np.array_equal(ours < 0, ref.labels_ < 0)
    assert adjusted_rand_score(ours[is_core], ref.labels_[is_core]) == 1.0


def test_laf_with_exact_counts_and_alpha_one_equals_exact():
    X = unit_blobs(seed=2)
    neighbors, _ = lr.radius_neighbors(X, lr.euclidean_eps(0.2))
    exact, is_core = lr.exact_dbscan(neighbors, 5)
    counts = np.array([len(nb) for nb in neighbors], dtype=np.float32)
    labels, info, _ = lr.laf_dbscan(neighbors, is_core, counts, 5, 1.0)
    assert info["skipped_true_core"] == 0
    assert adjusted_rand_score(exact, labels) == 1.0


def line_case():
    x = np.array([0.0, 0.2, 0.4, 0.55, 1.1])
    X = np.stack([x, np.zeros_like(x)], axis=1)
    neighbors, _ = lr.radius_neighbors(X, 0.6)
    exact, is_core = lr.exact_dbscan(neighbors, 3)
    pred = np.array([10, 10, 10, 1, 1], dtype=np.float32)
    return neighbors, exact, is_core, pred


def test_repair_flags_skipped_core_but_leaves_its_border_point_as_noise():
    neighbors, exact, is_core, pred = line_case()
    assert is_core.tolist() == [True, True, True, True, False]
    labels, info, state = lr.laf_dbscan(neighbors, is_core, pred, 3, 1.0)
    assert info["flagged_false_negatives"] == 1
    assert labels[4] == -1 and exact[4] >= 0


def test_requery_recovers_point_reached_only_by_flagged_core():
    neighbors, exact, is_core, pred = line_case()
    _, _, state = lr.laf_dbscan(neighbors, is_core, pred, 3, 1.0)
    labels, info = lr.requery_extension(neighbors, state, 3)
    assert info["extra_queries"] == 1
    assert adjusted_rand_score(exact, labels) == 1.0


def test_requery_only_queries_true_cores_and_keeps_labeled_points():
    X = unit_blobs(seed=3, n=400)
    neighbors, _ = lr.radius_neighbors(X, lr.euclidean_eps(0.2))
    exact, is_core = lr.exact_dbscan(neighbors, 5)
    rng = np.random.default_rng(3)
    counts = np.array([len(nb) for nb in neighbors], dtype=np.float32) * rng.uniform(0.3, 1.2, len(X))
    control, _, state = lr.laf_dbscan(neighbors, is_core, counts.astype(np.float32), 5, 1.5)
    ext, info = lr.requery_extension(neighbors, state, 5)
    assert info["extra_queries"] >= info["initially_flagged"]
    assert np.all(ext[control >= 0] >= 0)
    assert np.all(is_core[state["flagged"]])


def test_split_and_cohort_rules_are_deterministic():
    labels = np.array([-1, 0, 0, -1, 1, 1, 1, -1, 2, -1] * 30)
    labels[labels >= 0] += np.repeat(np.arange(30), 6)[: (labels >= 0).sum()] * 3
    table = lr.units(labels)
    dev, pool = lr.split(table)
    assert not np.any(dev & pool) and np.all(dev | pool)
    a = lr.cohort_units(table, pool, 0.5)
    b = lr.cohort_units(table, pool, 0.5)
    assert np.array_equal(a, b) and not np.any(a & dev)
    assert np.all(lr.cohort_units(table, pool, 0.25) <= lr.cohort_units(table, pool, 0.5))
