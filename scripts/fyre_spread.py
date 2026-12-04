"""Does assimilation narrow FYRE Hydro's ensemble once a station is observed?

Usage: python scripts/fyre_spread.py [--stations N]

For N stations resolved through the Explore2 table with the same area
(within 2 %), drawn with a fixed seed:

1. the relative spread of the ensemble, year by year: the standard
   deviation of the 25 members' annual mean flow, divided by their median;
2. the first day Hub'Eau publishes a daily discharge (QmnJ) for the
   station, the earliest date assimilation could start from (the
   observations FYRE assimilated may differ: an assumption to confirm);
3. the median relative spread over the 20 years before that day and the
   20 years after, and the same over 5 years. FYRE Climate also gets more
   stations over the century, which would narrow the ensemble gradually:
   a step at the first observation, seen in the short windows as much as
   in the long ones, points to the discharge assimilation instead.

Then, on the first station, a prototype of the ensemble summary of a trend
(dev/decisions.md): QA's Mann-Kendall test (AR1, 10 %) on each member, over
the whole record and over 1968-2012, summarised as the median slope, its
5-95 % range across members, and the share of members with a significant
trend in each direction.
"""

import argparse
import json
import time
import urllib.parse
import urllib.request
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

import card

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "fyre-hydro" / "v1"
UA = {"User-Agent": "card-api-lab"}


def first_observation(code: str) -> pd.Timestamp | None:
    url = ("https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab?"
           + urllib.parse.urlencode({"code_entite": code,
                                     "grandeur_hydro_elab": "QmnJ",
                                     "size": 1, "sort": "asc",
                                     "fields": "date_obs_elab"}))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                        timeout=60) as r:
                data = json.load(r)["data"]
            return pd.Timestamp(data[0]["date_obs_elab"]) if data else None
        except OSError:
            time.sleep(5 * (attempt + 1))
    return None


def annual(code_hydro2: str) -> pd.DataFrame:
    t = pq.read_table(SRC / "stations" / f"{code_hydro2}.parquet").to_pandas()
    t["year"] = pd.to_datetime(t["date"]).dt.year
    return t[t.year <= 2012].drop(columns="date").groupby("year").mean()


def main(n: int) -> None:
    codes = pd.read_csv(ROOT / "tables" / "fyre_codes.csv", dtype=str)
    codes["r"] = pd.to_numeric(codes["area_ratio"])
    ok = codes[(codes.resolution == "explore2") & codes.r.between(0.98, 1.02)]
    ok = ok.sample(min(n, len(ok)), random_state=2)
    rows = []
    for _, c in ok.iterrows():
        first = first_observation(c.code_station)
        if first is None or first.year < 1891 or first.year > 1992:
            continue
        a = annual(c.code_hydro2)
        spread = a.std(axis=1) / a.median(axis=1)
        y0 = first.year
        before = spread.loc[y0 - 20:y0 - 1].median()
        after = spread.loc[y0 + 1:y0 + 20].median()
        before5 = spread.loc[y0 - 5:y0 - 1].median()
        after5 = spread.loc[y0 + 1:y0 + 5].median()
        rows.append({"station": c.code_station, "first_obs": first.date(),
                     "spread_before": round(before, 4),
                     "spread_after": round(after, 4),
                     "ratio": round(after / before, 2),
                     "ratio_5y": round(after5 / before5, 2)})
    df = pd.DataFrame(rows).sort_values("first_obs")
    print(df.to_string(index=False))
    for col, w in (("ratio", 20), ("ratio_5y", 5)):
        print(f"dispersion relative après / avant la première observation, "
              f"{w} ans de part et d'autre : médiane {df[col].median():.2f}, "
              f"de {df[col].min():.2f} à {df[col].max():.2f}, sur {len(df)} stations")

    code = df.station.iloc[0]
    h2 = codes.loc[codes.code_station == code, "code_hydro2"].iloc[0]
    t = pq.read_table(SRC / "stations" / f"{h2}.parquet").to_pandas()
    long = t.melt(id_vars="date", var_name="member", value_name="Q")
    long["date"] = pd.to_datetime(long["date"])
    long["Q"] = long["Q"].astype("float64")
    for start in ("1871-01-01", "1968-01-01"):
        res = card.extract(long, cards=["QA"], default_period=[start, "2012-12-29"],
                           verbose=False)
        tr = card.trend(res, level=0.1, dependency="AR1", seed=0)["data"]
        tr = tr["QA"] if isinstance(tr, dict) else tr
        a = tr["a"].astype(float)
        print(f"résumé d'ensemble, QA à {code} depuis {start[:4]} : pente médiane "
              f"{a.median():+.4f} m3/s/an, 5-95 % [{a.quantile(.05):+.4f} ; "
              f"{a.quantile(.95):+.4f}], significative en hausse "
              f"{int(((tr.h) & (a > 0)).sum())}/25, en baisse "
              f"{int(((tr.h) & (a < 0)).sum())}/25")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stations", type=int, default=25)
    main(ap.parse_args().stations)
