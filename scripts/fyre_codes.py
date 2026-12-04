"""Resolve the FYRE Hydro codes (Hydro2, 8 characters) to Hydro3 stations.

Usage: python scripts/fyre_codes.py

Writes tables/fyre_codes.csv, one row per FYRE catchment:

- code_hydro2   the code FYRE gives (variable `code`, "Banque Hydro code")
- code_station  the Hydro3 station (10 characters), when resolved
- resolution    how it was resolved:
                  explore2         the Explore2 table (doi:10.57745/UTKWR5)
                  hubeau           the site has one station in Hub'Eau
                  hubeau_ambiguous the site has several stations: not chosen
                  unknown          neither source knows the code
- candidates    the stations of an ambiguous site, `|`-separated
- area_fyre     the catchment area in FYRE (km2), the one the mm/day use
- area_other    the area of the matched entity (Explore2 `surface_km2`, or
                Hub'Eau `surface_bv`), for a sanity check
- area_ratio    area_other / area_fyre

The Explore2 table is read first because it is a curated correspondence;
Hub'Eau's site referential only fills the gaps. Choosing among the
stations of an ambiguous site is a hydrological decision, left open.
"""

import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
HUBEAU = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/referentiel/"
UA = {"User-Agent": "card-api-lab"}


def hubeau(endpoint: str, attempts: int = 4, **params) -> list[dict]:
    """GET with retries: Hub'Eau is sometimes slow, as card-api knows."""
    url = HUBEAU + endpoint + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)["data"]
        except (TimeoutError, OSError):
            if attempt == attempts - 1:
                raise
            time.sleep(5 * (attempt + 1))


def main() -> None:
    fyre = pd.read_parquet(ROOT / "data/fyre-hydro/v1/stations.parquet")
    e2 = pd.read_csv(ROOT / "data/raw/explore2-points/stations_Explore2.csv",
                     dtype=str)
    by_h2 = e2.groupby("code_hydro2")

    rows, missing = [], []
    for code, area in zip(fyre["code"], fyre["area"]):
        row = {"code_hydro2": code, "code_station": "", "resolution": "",
               "candidates": "", "area_fyre": round(float(area), 1),
               "area_other": "", "area_ratio": ""}
        if code in by_h2.groups:
            g = by_h2.get_group(code)
            if len(g) == 1:
                row.update(code_station=g["code"].iloc[0],
                           resolution="explore2",
                           area_other=g["surface_km2"].iloc[0])
            else:
                row.update(resolution="explore2_ambiguous",
                           candidates="|".join(sorted(g["code"])))
        else:
            missing.append(code)
        rows.append(row)

    stations, sites = {}, {}
    for i in range(0, len(missing), 50):
        lot = ",".join(missing[i:i + 50])
        for s in hubeau("stations", code_site=lot, size=500,
                        fields="code_site,code_station"):
            stations.setdefault(s["code_site"], []).append(s["code_station"])
        for s in hubeau("sites", code_site=lot, size=500,
                        fields="code_site,surface_bv"):
            sites[s["code_site"]] = s.get("surface_bv")

    for row in rows:
        if row["resolution"]:
            continue
        found = sorted(stations.get(row["code_hydro2"], []))
        if len(found) == 1:
            row.update(code_station=found[0], resolution="hubeau",
                       area_other=sites.get(row["code_hydro2"]) or "")
        elif found:
            row.update(resolution="hubeau_ambiguous",
                       candidates="|".join(found),
                       area_other=sites.get(row["code_hydro2"]) or "")
        else:
            row["resolution"] = "unknown"
    for row in rows:
        if row["area_other"] not in ("", None):
            row["area_ratio"] = round(float(row["area_other"]) / row["area_fyre"], 3)

    out = ROOT / "tables" / "fyre_codes.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    df = pd.DataFrame(rows)
    print(df["resolution"].value_counts().to_string())
    r = pd.to_numeric(df["area_ratio"], errors="coerce")
    print(f"rapport des surfaces : médiane {r.median():.3f}, "
          f"hors de [0,9 ; 1,1] : {int(((r < 0.9) | (r > 1.1)).sum())} "
          f"sur {int(r.notna().sum())}")


if __name__ == "__main__":
    main()
