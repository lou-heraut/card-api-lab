"""Which unit is FYRE Hydro's `q` really in? Compare with Hub'Eau.

Usage: python scripts/check_fyre_units.py [--stations N]

The file says `q:units = "mm/day"`. This script takes N stations resolved
through the Explore2 table with the same catchment area on both sides
(within 2 %), reads Hub'Eau's observed daily discharge (QmnJ, m3/s) over
1968-2012, and compares its mean with FYRE's raw `q` (median of the 25
members) read two ways:

- as m3/s, the raw value;
- as mm/day, converted with q * area / 86.4.

The right reading is the one whose ratio to the observations stays near 1
across stations of very different sizes. FYRE assimilates these
observations, so a close match is expected where they exist.
"""

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "fyre-hydro" / "v1"
UA = {"User-Agent": "card-api-lab"}


def observed(code: str) -> pd.Series:
    url = ("https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab?"
           + urllib.parse.urlencode({
               "code_entite": code, "grandeur_hydro_elab": "QmnJ",
               "date_debut_obs_elab": "1968-01-01",
               "date_fin_obs_elab": "2012-12-31", "size": 20000,
               "fields": "code_station,date_obs_elab,resultat_obs_elab"}))
    rows = []
    while url:
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    d = json.load(r)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
        rows += d["data"]
        url = d.get("next")
    o = pd.DataFrame(rows)
    if o.empty:
        return pd.Series(dtype=float)
    o = o.dropna(subset=["resultat_obs_elab"])
    s = pd.Series(o["resultat_obs_elab"].to_numpy() / 1000.0,
                  index=pd.to_datetime(o["date_obs_elab"]))
    return s[~s.index.duplicated()]


def main(n: int) -> None:
    meta = pd.read_parquet(SRC / "stations.parquet")
    codes = pd.read_csv(ROOT / "tables" / "fyre_codes.csv", dtype=str)
    codes["r"] = pd.to_numeric(codes["area_ratio"])
    ok = codes[(codes.resolution == "explore2") & codes.r.between(0.98, 1.02)]
    ok = ok.sample(min(n, len(ok)), random_state=0)
    out = []
    for _, c in ok.iterrows():
        obs = observed(c.code_station)
        t = pq.read_table(SRC / "stations" / f"{c.code_hydro2}.parquet").to_pandas()
        raw = t.set_index(pd.to_datetime(t["date"])).drop(columns="date").median(axis=1)
        # FYRE lacks 2012-12-30 and 31 everywhere: compare on days both have.
        raw = raw.dropna()
        common = raw.index.intersection(obs.index)
        if len(common) < 3650:
            continue
        area = float(meta.loc[meta.code == c.code_hydro2, "area"].iloc[0])
        m_obs, m_raw = obs[common].mean(), raw[common].mean()
        out.append({"station": c.code_station, "km2": area, "days": len(common),
                    "obs_m3s": round(m_obs, 3),
                    "raw_as_m3s": round(m_raw / m_obs, 3),
                    "raw_as_mmday": round(m_raw * area / 86.4 / m_obs, 3),
                    "daily_corr": round(float(np.corrcoef(raw[common].to_numpy("float64"), obs[common].to_numpy("float64"))[0, 1]), 3)})
    df = pd.DataFrame(out).sort_values("km2")
    print(df.to_string(index=False))
    for col in ("raw_as_m3s", "raw_as_mmday"):
        print(f"{col:13s} rapport au débit observé : médiane {df[col].median():.3f}, "
              f"5-95 % [{df[col].quantile(.05):.3f} ; {df[col].quantile(.95):.3f}]")
    print(f"corrélation journalière médiane : {df.daily_corr.median():.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stations", type=int, default=30)
    main(ap.parse_args().stations)
