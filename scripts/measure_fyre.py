"""Measure what serving FYRE Hydro costs, from the two layouts.

Usage: python scripts/measure_fyre.py [--stations N] [--cards QA,VCN10,...]

Prints, for N stations drawn with a fixed seed:

1. exactness: the Parquet rewrite equals the published NetCDF, value by
   value, NaN positions included;
2. the time to read one station (25 members) from each layout;
3. the time to turn it into card's input (long format);
4. the time card takes on one station and its 25 members, per card, and
   the trend on top: ONE run each, after a warm-up call, so a rough
   figure, not a median.

Missing values are counted, not assumed absent: FYRE lacks 2012-12-30 and
31 everywhere, and one station is empty.

Step 4 passes the member as the series identifier, one station at a time:
that is the single-identifier form stase extraction supports today. Several
stations at once need two identifier columns (station, member), which stase
extraction does not unite yet (message to stase of 2026-12-04): not
worked around here.

Timings of steps 2 and 3 are wall-clock medians of three runs on a warm
page cache. They rank the layouts; they do not predict a cold read on the
VM.
"""

import argparse
import statistics
import time
import warnings
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

import card

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "fyre-hydro" / "FYRE_Hydro_V1.nc"
OUT = ROOT / "data" / "fyre-hydro" / "v1"


def to_card_input(table: pd.DataFrame) -> pd.DataFrame:
    """Wide -> long, the member as series identifier. `q` is taken as m3/s,
    against the file's units attribute (scripts/check_fyre_units.py)."""
    long = table.melt(id_vars="date", var_name="member", value_name="Q")
    long["Q"] = long["Q"].astype("float64")
    long["date"] = pd.to_datetime(long["date"])
    return long[["member", "date", "Q"]]


def chrono(fn, repeat=3):
    out, times = None, []
    for _ in range(repeat):
        t = time.perf_counter()
        out = fn()
        times.append(time.perf_counter() - t)
    return out, statistics.median(times)


def main(n: int, cards: list[str]) -> None:
    meta = pd.read_parquet(OUT / "stations.parquet")
    rng = np.random.default_rng(0)
    idx = sorted(rng.choice(len(meta), size=n, replace=False))
    f = h5py.File(SRC, "r")
    q = f["q"]

    nc_t, pq_t, conv_t, ecarts, nan_frac = [], [], [], 0, []
    for j in idx:
        code = meta.code[j]
        a, t1 = chrono(lambda: q[:, :, j])
        b, t2 = chrono(lambda: pq.read_table(OUT / "stations" / f"{code}.parquet").to_pandas())
        vals = b.drop(columns="date").to_numpy()
        ecarts += int(not np.array_equal(a, vals, equal_nan=True))
        nan_frac.append(int(np.isnan(a).all(axis=1).sum()))
        _, t3 = chrono(lambda: to_card_input(b))
        nc_t.append(t1); pq_t.append(t2); conv_t.append(t3)
    print(f"1. exactitude : {n - ecarts}/{n} stations identiques au NetCDF, NaN compris")
    print(f"   jours manquants par station : médiane {statistics.median(nan_frac)}, max {max(nan_frac)}")
    print(f"2. lecture d'une station (25 membres) : NetCDF {statistics.median(nc_t)*1e3:.0f} ms, "
          f"Parquet {statistics.median(pq_t)*1e3:.0f} ms")
    print(f"3. passage au format de card (long, m3/s) : {statistics.median(conv_t)*1e3:.0f} ms")

    j = idx[0]
    table = pq.read_table(OUT / "stations" / f"{meta.code[j]}.parquet").to_pandas()
    data = to_card_input(table)
    card.extract(data, cards=["QA"], verbose=False)          # warm-up
    print(f"4. card sur {meta.code[j]}, 25 membres, 1871-2012, une mesure :")
    for c in cards:
        res, t = chrono(lambda: card.extract(data, cards=[c], verbose=False), repeat=1)
        out = res["data"] if not isinstance(res["data"], dict) else res["data"][c]
        print(f"   {c:8s} {t:6.2f} s  ({len(out)} lignes)")
    res = card.extract(data, cards=["QA"], verbose=False)
    _, t = chrono(lambda: card.trend(res, level=0.1, dependency="AR1", seed=0), repeat=1)
    print(f"   tendance QA (AR1) sur les 25 séries : {t:.2f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stations", type=int, default=20)
    ap.add_argument("--cards", default="QA,QMNA,VCN10,QJXA,dtLF")
    a = ap.parse_args()
    main(a.stations, a.cards.split(","))
