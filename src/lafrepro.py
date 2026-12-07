"""Exact DBSCAN, a LAF-DBSCAN replay and the re-query extension, reimplemented from Algorithms 1 to 3
of arXiv 2302.03136v1 for unit vectors with a cosine eps.

Every method reads neighbor lists from one precomputed table, but only the lists of the range queries
that method would execute. Query counts are therefore counted, not timed.
"""
import hashlib
import heapq
import math
from collections import deque

import numpy as np
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score

SPLIT_SALT = "laf-ms50k-split-v1"
DEV_MODULUS = 5
JACKKNIFE_GROUPS = 20


def euclidean_eps(eps_cos):
    """Equation 1 of the paper: Euclidean distance between unit vectors at cosine distance eps_cos."""
    return math.sqrt(2.0 * eps_cos)


def radius_neighbors(X, eps, block=1024, boundary=1e-9):
    """Indices j with ||X[i] - X[j]|| <= eps for every i (self included).

    Squared distances come from float64 matrix products; any pair within `boundary` of eps squared is
    recomputed as a direct sum of squared differences so the eps cut matches a tree search.
    """
    X = np.ascontiguousarray(X, dtype=np.float64)
    sq = np.einsum("ij,ij->i", X, X)
    eps2 = eps * eps
    out = []
    rechecked = 0
    for start in range(0, len(X), block):
        rows = X[start:start + block]
        # numpy 2.x on the macOS Accelerate backend raises spurious floating-point warnings in matmul;
        # the finiteness check below is the real guard.
        with np.errstate(all="ignore"):
            d2 = sq[start:start + block, None] + sq[None, :] - 2.0 * (rows @ X.T)
        if not np.isfinite(d2).all():
            raise FloatingPointError("non-finite squared distance in block starting at row %d" % start)
        inside = d2 <= eps2
        near_r, near_c = np.nonzero(np.abs(d2 - eps2) <= boundary)
        for r, c in zip(near_r, near_c):
            diff = rows[r] - X[c]
            inside[r, c] = math.sqrt(float(diff @ diff)) <= eps
        rechecked += len(near_r)
        out.extend(np.flatnonzero(inside[r]).astype(np.int64) for r in range(len(rows)))
    return out, rechecked


def core_mask(neighbors, min_pts):
    return np.fromiter((len(nb) >= min_pts for nb in neighbors), dtype=bool, count=len(neighbors))


def expand_clusters(neighbors, is_core):
    """Breadth-first DBSCAN expansion over core points in index order; a border point keeps the first
    cluster that reaches it, and unreached points stay -1."""
    n = len(neighbors)
    labels = np.full(n, -1, dtype=np.int64)
    cid = 0
    for i in np.flatnonzero(is_core):
        if labels[i] != -1:
            continue
        labels[i] = cid
        queue = deque([i])
        while queue:
            p = queue.popleft()
            for q in neighbors[p]:
                if labels[q] == -1:
                    labels[q] = cid
                    if is_core[q]:
                        queue.append(q)
        cid += 1
    return labels


class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, a):
        root = a
        while self.parent.get(root, root) != root:
            root = self.parent[root]
        while self.parent.get(a, a) != root:
            self.parent[a], a = root, self.parent[a]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)

    def relabel(self, labels):
        out = labels.copy()
        mask = out >= 0
        out[mask] = [self.find(int(c)) for c in out[mask]]
        return out


def exact_dbscan(neighbors, min_pts):
    is_core = core_mask(neighbors, min_pts)
    return expand_clusters(neighbors, is_core), is_core


def laf_dbscan(neighbors, true_core, pred_counts, min_pts, alpha):
    """LAF-DBSCAN with the repair step (Algorithms 1 to 3), following the released code path:
    points predicted core are double-checked with a kNN test, only confirmed cores run range queries,
    and those queries alone supply the partial neighbors of skipped points."""
    n = len(neighbors)
    pred_core = pred_counts >= alpha * min_pts
    stop = ~pred_core
    confirmed = pred_core & true_core
    labels = expand_clusters(neighbors, confirmed)
    partial = [[] for _ in range(n)]
    for c in np.flatnonzero(confirmed):
        for q in neighbors[c]:
            if stop[q]:
                partial[q].append(int(c))
    flagged = np.array([stop[i] and len(partial[i]) >= min_pts for i in range(n)], dtype=bool)
    uf = _UnionFind()
    for p in np.flatnonzero(flagged):
        clusters = [int(labels[c]) for c in partial[p] if labels[c] >= 0]
        for c in clusters[1:]:
            uf.union(clusters[0], c)
    labels = uf.relabel(labels)
    info = {
        "alpha": alpha,
        "points": n,
        "predicted_core": int(pred_core.sum()),
        "confirmed_core": int(confirmed.sum()),
        "skipped_queries": int(stop.sum()),
        "true_core": int(true_core.sum()),
        "skipped_true_core": int((stop & true_core).sum()),
        "flagged_false_negatives": int(flagged.sum()),
    }
    state = {"stop": stop, "confirmed": confirmed, "partial_counts": np.array([len(p) for p in partial]),
             "flagged": flagged, "labels": labels}
    return labels, info, state


def requery_extension(neighbors, state, min_pts):
    """Run the skipped range query of every flagged point, treat it as core, and repeat while the new
    queries push further skipped points to min_pts partial neighbors."""
    stop = state["stop"]
    labels = state["labels"].copy()
    is_core = state["confirmed"].copy()
    partial = state["partial_counts"].copy()
    heap = [int(p) for p in np.flatnonzero(state["flagged"])]
    heapq.heapify(heap)
    pushed = set(heap)
    queried = []
    labeled_by = np.full(len(labels), -1, dtype=np.int64)
    uf = _UnionFind()
    while heap:
        p = heapq.heappop(heap)
        queried.append(p)
        is_core[p] = True
        own = int(labels[p])
        for q in neighbors[p]:
            q = int(q)
            if q == p:
                continue
            if is_core[q] and labels[q] >= 0:
                uf.union(own, int(labels[q]))
            elif labels[q] == -1:
                labels[q] = own
                labeled_by[q] = p
            if stop[q] and not is_core[q]:
                partial[q] += 1
                if partial[q] >= min_pts and q not in pushed:
                    pushed.add(q)
                    heapq.heappush(heap, q)
    labels = uf.relabel(labels)
    info = {"extra_queries": len(queried), "initially_flagged": int(state["flagged"].sum()),
            "flagged_in_chain": len(queried) - int(state["flagged"].sum()), "labeled_by": labeled_by}
    return labels, info


def partition_scores(reference, labels, points=None):
    if points is not None:
        reference, labels = reference[points], labels[points]
    return {"ari": float(adjusted_rand_score(reference, labels)),
            "ami": float(adjusted_mutual_info_score(reference, labels))}


def _hash(key):
    return int(hashlib.sha256(f"{SPLIT_SALT}:{key}".encode()).hexdigest()[:16], 16)


def units(exact_labels):
    """One unit per exact cluster (keyed by its smallest point index) and one per exact noise point."""
    n = len(exact_labels)
    unit_of = np.empty(n, dtype=np.int64)
    keys, kinds = [], []
    first = {}
    for i in range(n):
        c = int(exact_labels[i])
        if c < 0:
            unit_of[i] = len(keys)
            keys.append(i)
            kinds.append("noise")
        elif c in first:
            unit_of[i] = first[c]
        else:
            first[c] = len(keys)
            unit_of[i] = len(keys)
            keys.append(i)
            kinds.append("cluster")
    hashes = np.array([_hash(k) for k in keys], dtype=object)
    return {"unit_of": unit_of, "keys": keys, "kinds": kinds, "hash": hashes}


def split(unit_table):
    """Development slice: units whose hash is 0 mod DEV_MODULUS. Everything else is the evaluation pool."""
    dev = np.array([h % DEV_MODULUS == 0 for h in unit_table["hash"]], dtype=bool)
    return dev, ~dev


def cohort_units(unit_table, pool, fraction):
    """The first ceil(fraction * stratum size) pool units of each stratum (cluster, noise) in hash order."""
    chosen = []
    for kind in ("cluster", "noise"):
        idx = [u for u in np.flatnonzero(pool) if unit_table["kinds"][u] == kind]
        idx.sort(key=lambda u: unit_table["hash"][u])
        chosen += idx[:math.ceil(fraction * len(idx))]
    mask = np.zeros(len(unit_table["keys"]), dtype=bool)
    mask[chosen] = True
    return mask


def points_of(unit_table, unit_mask):
    return np.flatnonzero(unit_mask[unit_table["unit_of"]])


def jackknife_se(unit_table, unit_mask, statistic, groups=JACKKNIFE_GROUPS):
    """Delete-a-group jackknife over units; statistic(points) -> float."""
    members = np.flatnonzero(unit_mask)
    group = {int(u): (unit_table["hash"][u] // DEV_MODULUS) % groups for u in members}
    full = statistic(points_of(unit_table, unit_mask))
    loo = []
    for g in range(groups):
        keep = unit_mask.copy()
        for u, gu in group.items():
            if gu == g:
                keep[u] = False
        loo.append(statistic(points_of(unit_table, keep)))
    loo = np.array(loo)
    se = math.sqrt((groups - 1) / groups * float(((loo - loo.mean()) ** 2).sum()))
    return full, se
