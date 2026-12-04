"""Catchment means of SIM2, for every Explore2 catchment at once.

Usage: python scripts/sim2_aggregate.py [--sim2 DIR] [--since YYYY-MM-DD]

Reads the SIM2 files of safran-fairy (data/raw/sim2/ on the workstation,
/var/lib/safran-fairy/04_data-output on the VM) and the weights of
scripts/sim2_weights.py, and writes data/sim2-bv/series/<code>.parquet,
one row per day, the variables under the names card reads
(card/src/card/inputs.yaml):

    R    PRELIQ + PRENEI   mm     total precipitation
    Rl   PRELIQ            mm     liquid precipitation
    Rs   PRENEI            mm     solid precipitation
    T    T                 degC   mean air temperature
    ETP  ETP               mm     potential evapotranspiration (FAO-56)

Each variable is read by slabs of 128 days, the depth of the files' own
chunks, all cells at once, and reduced with the weights: one pass over a
file whatever the number of catchments. `--since` only aggregates from a
date on (Météo-France revises the last four years twice a month, README of
safran-fairy) and prints the time, without writing: it measures what an
incremental update would cost.

A mean is linear, so R is the mean of PRELIQ + PRENEI cell by cell, which
equals the sum of the two means.
"""

import argparse
import resource
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sim2-bv"
SOURCES = {"Rl": "PRELIQ", "Rs": "PRENEI", "T": "T", "ETP": "ETP"}
NX = 143
DEPTH = 128


def operator(weights: pd.DataFrame):
    """The catchment codes, the cells used, and the weights as a sparse
    matrix (cells used x catchments).

    Measured on 128 days of T: 0.017 s for the sparse product, against
    0.7 s for a numpy `reduceat` over the same pairs, equal to 4e-13. Only
    the cells some catchment uses are read into the product, so a missing
    value inside a catchment makes its mean missing instead of counting as
    zero.
    """
    codes, basin = np.unique(weights["code"].to_numpy(), return_inverse=True)
    flat = weights["iy"].to_numpy() * NX + weights["ix"].to_numpy()
    used, row = np.unique(flat, return_inverse=True)
    w = sp.csc_matrix((weights["weight"].to_numpy(dtype="float64"), (row, basin)),
                      shape=(len(used), len(codes)))
    return codes, used, w


def aggregate(path: Path, var: str, op, first: int = 0) -> np.ndarray:
    codes, used, w = op
    with h5py.File(path, "r") as f:
        v = f[var]
        n = v.shape[0]
        out = np.empty((n - first, len(codes)), dtype="float32")
        for t0 in range(first - first % DEPTH, n, DEPTH):
            slab = v[t0:t0 + DEPTH]
            slab = slab.reshape(slab.shape[0], -1)[:, used]    # (days, cells used)
            means = np.asarray(slab.astype("float64") @ w)
            lo = max(t0, first)
            out[lo - first:t0 + slab.shape[0] - first] = means[lo - t0:]
    return out


def dates_of(path: Path, first: int = 0):
    with h5py.File(path, "r") as f:
        t = f["time"][first:]
    return np.datetime64("1970-01-01") + t.astype("int64").astype("timedelta64[D]")


def main(sim2: Path, since: str | None) -> None:
    files = {k: next(sim2.glob(f"{v}_QUOT_SIM2_*.nc")) for k, v in SOURCES.items()}
    op = operator(pd.read_parquet(OUT / "weights.parquet"))
    dates = dates_of(files["T"])
    first = 0 if since is None else int(np.searchsorted(dates, np.datetime64(since)))
    t_all = time.perf_counter()
    arrays = {}
    for k, path in files.items():
        t = time.perf_counter()
        arrays[k] = aggregate(path, SOURCES[k], op, first)
        print(f"  {k:4s} ({SOURCES[k]}) : {time.perf_counter() - t:5.1f} s, "
              f"{arrays[k].shape[0]} jours", flush=True)
    arrays["R"] = arrays["Rl"] + arrays["Rs"]
    print(f"agrégation : {time.perf_counter() - t_all:.0f} s, "
          f"mémoire maximale {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} Go")
    if since is not None:
        return

    t = time.perf_counter()
    (OUT / "series").mkdir(parents=True, exist_ok=True)
    day = pa.array(dates[first:], type=pa.date32())
    cols = ["R", "Rl", "Rs", "T", "ETP"]
    options = dict(compression="zstd", use_dictionary=False,
                   column_encoding={"date": "DELTA_BINARY_PACKED",
                                    **{c: "BYTE_STREAM_SPLIT" for c in cols}})
    for j, code in enumerate(op[0]):
        table = pa.table({"date": day, **{c: arrays[c][:, j] for c in cols}})
        pq.write_table(table, OUT / "series" / f"{code}.parquet", **options)
    size = sum(p.stat().st_size for p in (OUT / "series").glob("*.parquet"))
    print(f"écriture de {len(op[0])} bassins : {time.perf_counter() - t:.0f} s, "
          f"{size / 1e9:.2f} Go")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim2", type=Path, default=ROOT / "data/raw/sim2")
    ap.add_argument("--since", default=None)
    a = ap.parse_args()
    main(a.sim2, a.since)
