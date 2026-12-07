"""Paths, input checks and toolkit access shared by the runners."""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
TOOLKIT = Path(os.environ.get("PRT_TOOLKIT", PKG.parents[1] / "toolkit"))
sys.path.insert(0, str(TOOLKIT))
sys.path.insert(0, str(PKG / "src"))

from prt import integrity  # noqa: E402

DATA = PKG / "private/laf-code/ds/MS_50k.test.npy"
PRED = PKG / "private/laf-code/prediction/MS_50k_eps_0.55_tau_5.output"
SHA256 = {
    DATA: "f8d31ed9af64925abcf977011237bbd2c152240dee0bf7790bc128fa9f6edf0c",
    PRED: "f69307837c1b08f081a9ae89ac74b4ecbd739dbccf3702f2ba7a6a8dee3aaae8",
}
EPS_COS = 0.55
MIN_PTS = 5
ALPHA = 1.5


def load_inputs():
    for path, digest in SHA256.items():
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"input {path.name} sha256 {got} does not match {digest}")
    X = np.load(DATA, allow_pickle=False).astype(np.float32)
    pred = np.load(PRED, allow_pickle=False)[:, 0]
    return X, pred


def refuse_existing(path):
    if Path(path).exists():
        raise SystemExit(f"refusing to overwrite {path}")
