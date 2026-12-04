"""Check and time SIM2 averaged over catchments, after sim2_aggregate.py.

Usage: python scripts/measure_sim2.py

1. reduction of one slab of 128 days of T: numpy `reduceat` (the first
   version of sim2_aggregate.py) against the sparse product it uses now,
   time and largest difference;
2. independent control: for four catchments drawn with a fixed seed and the
   largest one, the stored mean of T against a weighted sum done cell by
   cell on 30 random days;
3. orders of magnitude on the Ill at Altkirch (A105003001), 1959-2025;
4. card on the first 200 catchments, 1968-2025, one run per card after a
   warm-up call.

The incremental run quoted in dev/plans/2026-12-04_safran-bv.md is
`python scripts/sim2_aggregate.py --since 2022-12-01`.
"""

import glob
import sys
import time
import warnings
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

import card

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim2_aggregate import NX, operator  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sim2-bv"


def main() -> None:
    weights = pd.read_parquet(OUT / "weights.parquet")
    catch = pd.read_parquet(OUT / "catchments.parquet")
    path = glob.glob(str(ROOT / "data/raw/sim2/T_QUOT_SIM2_*.nc"))[0]
    f = h5py.File(path, "r")["T"]

    slab = f[0:128].reshape(128, -1)
    codes, used, w = operator(weights)
    t = time.perf_counter()
    sparse = np.asarray(slab[:, used].astype("float64") @ w)
    t_sparse = time.perf_counter() - t
    _, starts = np.unique(weights["code"].to_numpy(), return_index=True)
    order = np.argsort(starts)
    flat = weights["iy"].to_numpy() * NX + weights["ix"].to_numpy()
    t = time.perf_counter()
    dense = np.add.reduceat(slab[:, flat].astype("float64") * weights["weight"].to_numpy(),
                            np.sort(starts), axis=1)
    t_reduce = time.perf_counter() - t
    # reduceat follows the order of first appearance, np.unique the sorted codes
    dense = dense[:, np.argsort(order)]
    print(f"1. une tranche de 128 jours : reduceat {t_reduce:.3f} s, produit creux "
          f"{t_sparse:.3f} s, écart max {np.max(np.abs(dense - sparse)):.1e}")

    rng = np.random.default_rng(1)
    picks = list(rng.choice(catch.code, 4, replace=False)) + [catch.loc[catch.n_cells.idxmax(), "code"]]
    for code in picks:
        g = weights[weights.code == code]
        days = np.sort(rng.choice(f.shape[0], 30, replace=False))
        ref = np.zeros(30)
        for iy, ix, wt in zip(g.iy, g.ix, g.weight):
            ref += wt * f[days, iy, ix].astype("float64")
        got = pd.read_parquet(OUT / "series" / f"{code}.parquet")["T"].to_numpy()[days]
        print(f"2. {code} ({len(g)} mailles) : écart max {np.max(np.abs(got - ref)):.1e} °C")

    s = pd.read_parquet(OUT / "series" / "A105003001.parquet")
    s["year"] = pd.to_datetime(s["date"]).dt.year
    a = s[s.year.between(1959, 2025)].groupby("year").agg(
        R=("R", "sum"), T=("T", "mean"), ETP=("ETP", "sum"))
    print(f"3. A105003001, 1959-2025 : R {a.R.mean():.0f} mm/an, T {a['T'].mean():.1f} °C, "
          f"ETP {a.ETP.mean():.0f} mm/an")

    frames = []
    for code in sorted(catch.code)[:200]:
        x = pd.read_parquet(OUT / "series" / f"{code}.parquet")
        x.insert(0, "code_station", code)
        frames.append(x)
    data = pd.concat(frames, ignore_index=True)
    data["date"] = pd.to_datetime(data["date"])
    period = ["1968-01-01", "2025-12-31"]
    card.extract(data[["code_station", "date", "T"]].astype({"T": "float64"}),
                 cards=["TA"], default_period=period, verbose=False)        # warm-up
    for fiche, var in (("RA", "R"), ("dtCDDA", "R"), ("TA", "T"), ("ETPA", "ETP")):
        d = data[["code_station", "date", var]].astype({var: "float64"})
        t = time.perf_counter()
        card.extract(d, cards=[fiche], default_period=period, verbose=False)
        print(f"4. {fiche:7s} sur 200 bassins, 1968-2025 : {time.perf_counter() - t:.2f} s")


if __name__ == "__main__":
    main()
