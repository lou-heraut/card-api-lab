"""Write the store: each source in the common form card-api would read.

Usage: python scripts/build_store.py [fyre-hydro] [sim2-bv]

The form, proposed in dev/plans/2026-12-04_architecture.md (section 5):

    store/<source>/<version>/
      manifest.json          what the source is
      stations.parquet       one row per series file: its code, the Hydro3
                             station when known, position, area
      series/<code>.parquet  one row per day: `date`, then the variables
                             under card's names and units; an ensemble
                             source has one column per member and variable,
                             `<var>.<member>` (Q.m01 ... Q.m25)
      fingerprints.parquet   code -> fingerprint of its series file

Units are card's (card/src/card/inputs.yaml): the producer converts, so
the service knows nothing of a source's conventions. FYRE needs no
conversion: its `q` is labelled mm/day but behaves as m3/s against Hub'Eau
(scripts/check_fyre_units.py). The station of FYRE that holds no value at
all (H4033010) gets no series: a source has no series for what it does
not cover.

The fingerprint of a series file is the SHA-256 of its bytes, prefixed by
the scheme. It is a comparison token, as in card-api: two equal
fingerprints mean the same file, it is not meant to be recomputed from the
data by someone else.
"""

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "store"


def commit() -> str | None:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def write_options(columns):
    return dict(compression="zstd", use_dictionary=False,
                column_encoding={"date": "DELTA_BINARY_PACKED",
                                 **{c: "BYTE_STREAM_SPLIT" for c in columns}})


def file_fingerprint(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def finish(out: Path, manifest: dict, stations: pd.DataFrame) -> None:
    stations.to_parquet(out / "stations.parquet", index=False)
    fps = pd.DataFrame({"code": stations["code"]})
    fps["fingerprint"] = [file_fingerprint(out / "series" / f"{c}.parquet")
                          for c in fps["code"]]
    fps.to_parquet(out / "fingerprints.parquet", index=False)
    manifest["produced_at"] = dt.datetime.now(dt.timezone.utc).replace(
        microsecond=0).isoformat()
    manifest["producer"] = {"name": "card-api-lab", "commit": commit()}
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    size = sum(p.stat().st_size for p in (out / "series").glob("*.parquet"))
    print(f"{manifest['source']} : {len(stations)} séries, {size / 1e9:.2f} Go")


def fyre_hydro() -> None:
    src = ROOT / "data" / "fyre-hydro" / "v1"
    out = STORE / "fyre-hydro" / "v1"
    (out / "series").mkdir(parents=True, exist_ok=True)
    meta = pd.read_parquet(src / "stations.parquet")
    codes = pd.read_csv(ROOT / "tables" / "fyre_codes.csv", dtype=str)
    members = [f"m{m:02d}" for m in range(1, 26)]
    cols = [f"Q.{m}" for m in members]
    kept, last = [], None
    for code in meta["code"]:
        t = pq.read_table(src / "stations" / f"{code}.parquet")
        values = np.column_stack([t[m].to_numpy() for m in members])
        present = ~np.isnan(values).all(axis=1)
        if not present.any():
            continue                                 # an empty station: no series
        kept.append(code)
        day = t["date"].to_numpy()[present].max()
        last = day if last is None else max(last, day)
        q = {f"Q.{m}": t[m] for m in members}       # already m3/s, kept as is
        pq.write_table(pa.table({"date": t["date"], **q}),
                       out / "series" / f"{code}.parquet", **write_options(cols))
    meta = meta[meta["code"].isin(kept)]
    stations = meta.rename(columns={"area": "area_km2", "z": "altitude_m"})
    stations = stations.merge(
        codes[["code_hydro2", "code_station", "resolution", "area_ratio"]]
        .rename(columns={"code_hydro2": "code"}), on="code", how="left")
    stations["code_site"] = stations["code"]
    finish(out, {
        "source": "fyre-hydro",
        "title": "FYRE Hydro",
        "version": "1",
        "kind": "frozen",
        "doi": "10.57745/AKAFYC",
        "license": "CC-BY-SA-4.0",
        "cite": "Devers, A. et al., FYRE Hydro, Recherche Data Gouv, "
                "doi:10.57745/AKAFYC",
        "period": ["1871-01-01", str(last)],
        "variables": {"Q": {"unit": "m^{3}.s^{-1}",
                            "from": "q as published; its units attribute "
                                    "says mm/day, the values behave as m3/s "
                                    "against Hub'Eau (to confirm with the "
                                    "authors)"}},
        "members": {"names": members,
                    "meaning": "25-member ensemble: climate forcing "
                               "(FYRE Climate) and discharge measurement "
                               "uncertainty (Devers et al., HESS, 2024)"},
        "series_code": "code_site (Hydro2); code_station (Hydro3) in "
                       "stations.parquet when resolved, see `resolution`",
        "crs": {"x": "Lambert II etendu (EPSG:27572)"},
    }, stations)


def sim2_bv() -> None:
    src = ROOT / "data" / "sim2-bv"
    out = STORE / "sim2-bv" / "v1"
    (out / "series").mkdir(parents=True, exist_ok=True)
    catch = pd.read_parquet(src / "catchments.parquet")
    for code in catch["code"]:
        p = src / "series" / f"{code}.parquet"
        (out / "series" / p.name).write_bytes(p.read_bytes())
    first = pq.read_table(src / "series" / f"{catch['code'].iloc[0]}.parquet")
    stations = catch.rename(columns={"area_km2": "area_km2"})
    stations["code_station"] = stations["code"]
    finish(out, {
        "source": "sim2-bv",
        "title": "SIM2 (SAFRAN) moyenné sur les bassins Explore2",
        "version": "1",
        "kind": "revised-tail",
        "inputs": [
            {"title": "SIM2, safran-fairy", "license": "etalab-2.0",
             "producer": "Météo-France"},
            {"title": "Contours des entités hydrologiques Explore2",
             "doi": "10.57745/ZZH1YY", "license": "etalab-2.0"}],
        "license": "etalab-2.0",
        "period": [str(first["date"][0]), str(first["date"][-1])],
        "variables": {
            "R": {"unit": "mm", "from": "PRELIQ + PRENEI"},
            "Rl": {"unit": "mm", "from": "PRELIQ"},
            "Rs": {"unit": "mm", "from": "PRENEI"},
            "T": {"unit": "°C", "from": "T"},
            "ETP": {"unit": "mm", "from": "ETP (Penman-Monteith FAO-56)"}},
        "members": None,
        "series_code": "code_station (Hydro3), the Explore2 `CODE`",
        "method": "area-weighted mean of the 8 km cells over the part of "
                  "the catchment inside the SAFRAN domain "
                  "(scripts/sim2_weights.py, scripts/sim2_aggregate.py)",
    }, stations)


if __name__ == "__main__":
    todo = {"fyre-hydro": fyre_hydro, "sim2-bv": sim2_bv}
    for name in sys.argv[1:] or todo:
        todo[name]()
